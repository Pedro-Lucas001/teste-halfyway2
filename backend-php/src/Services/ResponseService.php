<?php

declare(strict_types=1);

namespace App\Services;

class ResponseService
{
    public static function json(mixed $data, int $statusCode = 200): never
    {
        http_response_code($statusCode);
        header('Content-Type: application/json; charset=utf-8');
        echo json_encode($data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
        exit;
    }

    public static function error(string $message, int $statusCode = 400, array $details = []): never
    {
        $payload = [
            'error' => true,
            'message' => $message,
        ];

        if (!empty($details)) {
            $payload['details'] = $details;
        }

        self::json($payload, $statusCode);
    }

    public static function getJsonBody(): array
    {
        $raw = file_get_contents('php://input');
        if ($raw === false || trim($raw) === '') {
            return [];
        }

        $decoded = json_decode($raw, true);
        if (json_last_error() !== JSON_ERROR_NONE || !is_array($decoded)) {
            self::error('Payload JSON inválido.', 400);
        }

        return $decoded;
    }
}
