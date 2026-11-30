<?php

declare(strict_types=1);

namespace App\Middleware;

use App\Services\JwtService;
use App\Services\ResponseService;
use Throwable;

class AuthMiddleware
{
    private JwtService $jwtService;

    public function __construct(?JwtService $jwtService = null)
    {
        $this->jwtService = $jwtService ?? new JwtService();
    }

    public function authenticate(): array
    {
        $authHeader = $this->extractAuthorizationHeader();
        if ($authHeader === null || !preg_match('/^Bearer\s+(.+)$/i', trim($authHeader), $matches)) {
            ResponseService::error('Token de autenticação ausente ou inválido.', 401);
        }

        $token = trim($matches[1]);
        try {
            return $this->jwtService->verifyToken($token);
        } catch (Throwable $e) {
            ResponseService::error('Não autorizado: ' . $e->getMessage(), 401);
        }
    }

    private function extractAuthorizationHeader(): ?string
    {
        if (!empty($_SERVER['HTTP_AUTHORIZATION'])) {
            return (string) $_SERVER['HTTP_AUTHORIZATION'];
        }

        if (!empty($_SERVER['REDIRECT_HTTP_AUTHORIZATION'])) {
            return (string) $_SERVER['REDIRECT_HTTP_AUTHORIZATION'];
        }

        if (function_exists('getallheaders')) {
            $headers = getallheaders();
            if (is_array($headers)) {
                foreach ($headers as $key => $value) {
                    if (strtolower((string) $key) === 'authorization') {
                        return (string) $value;
                    }
                }
            }
        }

        return null;
    }
}
