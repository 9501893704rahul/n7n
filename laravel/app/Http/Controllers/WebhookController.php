<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Cache;

class WebhookController extends Controller
{
    /**
     * n8n Webhook URL - Set this in your .env file
     */
    private string $n8nWebhookUrl;

    public function __construct()
    {
        $this->n8nWebhookUrl = config('services.n8n.webhook_url');
    }

    /**
     * Handle contact form submission and forward to n8n
     */
    public function handleContactForm(Request $request)
    {
        // Validate incoming form data
        $validated = $request->validate([
            'name' => 'required|string|max:255',
            'email' => 'required|email|max:255',
            'phone' => 'nullable|string|max:20',
            'company' => 'nullable|string|max:255',
            'message' => 'required|string|max:5000',
            'source' => 'nullable|string|max:100',
        ]);

        // Generate unique submission ID for tracking
        $submissionId = $this->generateSubmissionId();

        // Check for duplicate submissions (prevent double-submit)
        if ($this->isDuplicateSubmission($validated['email'], $validated['message'])) {
            Log::warning('Duplicate form submission detected', [
                'email' => $validated['email'],
                'submission_id' => $submissionId
            ]);
            
            return response()->json([
                'success' => true,
                'message' => 'Form already submitted',
                'submission_id' => $submissionId
            ]);
        }

        // Prepare payload for n8n
        $payload = $this->preparePayload($validated, $submissionId, $request);

        // Send to n8n webhook
        $result = $this->sendToN8n($payload);

        if ($result['success']) {
            // Mark submission as processed
            $this->markSubmissionProcessed($validated['email'], $validated['message']);

            Log::info('Form submission sent to n8n successfully', [
                'submission_id' => $submissionId,
                'email' => $validated['email']
            ]);

            return response()->json([
                'success' => true,
                'message' => 'Thank you! Your message has been received.',
                'submission_id' => $submissionId
            ]);
        }

        // Log error but still acknowledge to user
        Log::error('Failed to send form submission to n8n', [
            'submission_id' => $submissionId,
            'error' => $result['error']
        ]);

        // Queue for retry (optional - implement queue job)
        $this->queueForRetry($payload);

        return response()->json([
            'success' => true,
            'message' => 'Thank you! Your message has been received.',
            'submission_id' => $submissionId
        ]);
    }

    /**
     * Prepare the payload for n8n webhook
     */
    private function preparePayload(array $data, string $submissionId, Request $request): array
    {
        return [
            'submission_id' => $submissionId,
            'timestamp' => now()->toIso8601String(),
            'form_data' => [
                'name' => $data['name'],
                'email' => $data['email'],
                'phone' => $data['phone'] ?? null,
                'company' => $data['company'] ?? null,
                'message' => $data['message'],
            ],
            'metadata' => [
                'source' => $data['source'] ?? 'website',
                'ip_address' => $request->ip(),
                'user_agent' => $request->userAgent(),
                'referrer' => $request->header('referer'),
                'landing_page' => $request->header('origin'),
            ],
            'processing' => [
                'status' => 'pending',
                'ai_processed' => false,
                'sheets_synced' => false,
            ]
        ];
    }

    /**
     * Send data to n8n webhook
     */
    private function sendToN8n(array $payload): array
    {
        if (empty($this->n8nWebhookUrl)) {
            return [
                'success' => false,
                'error' => 'n8n webhook URL not configured'
            ];
        }

        try {
            $response = Http::timeout(30)
                ->retry(3, 1000)
                ->withHeaders([
                    'Content-Type' => 'application/json',
                    'X-Webhook-Secret' => config('services.n8n.webhook_secret'),
                ])
                ->post($this->n8nWebhookUrl, $payload);

            if ($response->successful()) {
                return [
                    'success' => true,
                    'response' => $response->json()
                ];
            }

            return [
                'success' => false,
                'error' => 'HTTP ' . $response->status() . ': ' . $response->body()
            ];
        } catch (\Exception $e) {
            return [
                'success' => false,
                'error' => $e->getMessage()
            ];
        }
    }

    /**
     * Generate unique submission ID
     */
    private function generateSubmissionId(): string
    {
        return 'LEAD-' . strtoupper(substr(md5(uniqid(mt_rand(), true)), 0, 8));
    }

    /**
     * Check for duplicate submissions within 5 minutes
     */
    private function isDuplicateSubmission(string $email, string $message): bool
    {
        $hash = md5($email . $message);
        return Cache::has('form_submission_' . $hash);
    }

    /**
     * Mark submission as processed to prevent duplicates
     */
    private function markSubmissionProcessed(string $email, string $message): void
    {
        $hash = md5($email . $message);
        Cache::put('form_submission_' . $hash, true, now()->addMinutes(5));
    }

    /**
     * Queue failed submission for retry
     */
    private function queueForRetry(array $payload): void
    {
        // Store in database or cache for retry job
        Cache::put(
            'retry_submission_' . $payload['submission_id'],
            $payload,
            now()->addHours(24)
        );

        // Dispatch retry job (implement WebhookRetryJob)
        // WebhookRetryJob::dispatch($payload)->delay(now()->addMinutes(5));
    }

    /**
     * Health check endpoint for monitoring
     */
    public function healthCheck()
    {
        return response()->json([
            'status' => 'healthy',
            'timestamp' => now()->toIso8601String(),
            'n8n_configured' => !empty($this->n8nWebhookUrl),
        ]);
    }
}
