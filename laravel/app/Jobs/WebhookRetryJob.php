<?php

namespace App\Jobs;

use Illuminate\Bus\Queueable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Bus\Dispatchable;
use Illuminate\Queue\InteractsWithQueue;
use Illuminate\Queue\SerializesModels;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Cache;

class WebhookRetryJob implements ShouldQueue
{
    use Dispatchable, InteractsWithQueue, Queueable, SerializesModels;

    public int $tries = 5;
    public int $backoff = 60;
    public array $backoffStrategy = [60, 300, 900, 3600, 7200];

    private array $payload;

    public function __construct(array $payload)
    {
        $this->payload = $payload;
    }

    public function handle(): void
    {
        $webhookUrl = config('services.n8n.webhook_url');
        
        if (empty($webhookUrl)) {
            Log::error('WebhookRetryJob: n8n webhook URL not configured', [
                'submission_id' => $this->payload['submission_id'] ?? 'unknown'
            ]);
            return;
        }

        try {
            $response = Http::timeout(30)
                ->withHeaders([
                    'Content-Type' => 'application/json',
                    'X-Webhook-Secret' => config('services.n8n.webhook_secret'),
                    'X-Retry-Attempt' => $this->attempts(),
                ])
                ->post($webhookUrl, $this->payload);

            if ($response->successful()) {
                Log::info('WebhookRetryJob: Successfully sent on retry', [
                    'submission_id' => $this->payload['submission_id'],
                    'attempt' => $this->attempts()
                ]);
                Cache::forget('retry_submission_' . $this->payload['submission_id']);
                return;
            }

            throw new \Exception('HTTP ' . $response->status() . ': ' . $response->body());
            
        } catch (\Exception $e) {
            Log::warning('WebhookRetryJob: Attempt failed', [
                'submission_id' => $this->payload['submission_id'],
                'attempt' => $this->attempts(),
                'error' => $e->getMessage()
            ]);

            if ($this->attempts() >= $this->tries) {
                $this->storeInDeadLetterQueue();
            }

            throw $e;
        }
    }

    public function backoff(): array
    {
        return $this->backoffStrategy;
    }

    public function failed(\Throwable $exception): void
    {
        Log::error('WebhookRetryJob: Job failed permanently', [
            'submission_id' => $this->payload['submission_id'],
            'error' => $exception->getMessage()
        ]);
        $this->storeInDeadLetterQueue();
    }

    private function storeInDeadLetterQueue(): void
    {
        $deadLetter = Cache::get('dead_letter_queue', []);
        $deadLetter[] = [
            'payload' => $this->payload,
            'failed_at' => now()->toIso8601String(),
            'attempts' => $this->attempts(),
        ];
        Cache::put('dead_letter_queue', $deadLetter, now()->addDays(30));
    }
}
