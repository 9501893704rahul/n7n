<?php

return [
    /*
    |--------------------------------------------------------------------------
    | n8n Configuration
    |--------------------------------------------------------------------------
    |
    | Add this section to your existing config/services.php file
    |
    */

    'n8n' => [
        'webhook_url' => env('N8N_WEBHOOK_URL'),
        'webhook_secret' => env('N8N_WEBHOOK_SECRET'),
    ],

    // ... your other service configurations
];
