<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\WebhookController;

/*
|--------------------------------------------------------------------------
| API Routes for Webhook Integration
|--------------------------------------------------------------------------
|
| Add these routes to your existing api.php file
|
*/

// Contact form submission endpoint
Route::post('/webhook/contact-form', [WebhookController::class, 'handleContactForm'])
    ->middleware(['throttle:60,1']) // Rate limit: 60 requests per minute
    ->name('webhook.contact-form');

// Health check for monitoring
Route::get('/webhook/health', [WebhookController::class, 'healthCheck'])
    ->name('webhook.health');
