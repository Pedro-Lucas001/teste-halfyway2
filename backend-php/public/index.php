<?php

declare(strict_types=1);

// Global CORS headers for cross-origin access between React (5173), PHP (8000), and Python (8001)
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, PUT, PATCH, DELETE, OPTIONS');
header('Access-Control-Allow-Headers: Authorization, Content-Type, X-Requested-With, Accept');
header('Access-Control-Max-Age: 86400');

if (($_SERVER['REQUEST_METHOD'] ?? 'GET') === 'OPTIONS') {
    http_response_code(204);
    exit;
}

// Lightweight PSR-4 style autoloader for App\ namespace (zero external framework dependencies)
spl_autoload_register(static function (string $class): void {
    $prefix = 'App\\';
    $baseDir = dirname(__DIR__) . '/src/';

    if (!str_starts_with($class, $prefix)) {
        return;
    }

    $relativeClass = substr($class, strlen($prefix));
    $file = $baseDir . str_replace('\\', '/', $relativeClass) . '.php';

    if (file_exists($file)) {
        require_once $file;
    }
});

use App\Config\Database;
use App\Controllers\AuthController;
use App\Controllers\ChatLogController;
use App\Controllers\ItemController;
use App\Controllers\ServicoController;
use App\Middleware\AuthMiddleware;
use App\Services\ResponseService;

try {
    // Ensure database schema & seed exist on first request
    Database::getConnection();

    $method = strtoupper($_SERVER['REQUEST_METHOD'] ?? 'GET');
    $uriPath = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH);
    $path = rtrim((string) $uriPath, '/');
    if ($path === '') {
        $path = '/';
    }

    // Public Health Check
    if ($method === 'GET' && ($path === '/' || $path === '/api/health')) {
        ResponseService::json([
            'status' => 'ok',
            'service' => 'backend-php',
            'php_version' => PHP_VERSION,
            'timestamp' => gmdate('c'),
        ], 200);
    }

    // Public Auth Route
    if ($method === 'POST' && $path === '/api/auth/login') {
        (new AuthController())->login();
    }

    // Protected Routes - Require Valid JWT
    $authMiddleware = new AuthMiddleware();
    $authUser = $authMiddleware->authenticate();

    if ($method === 'GET' && $path === '/api/auth/me') {
        (new AuthController())->me($authUser);
    }

    // CRUD Itens (/api/itens and /api/itens/{id})
    if ($path === '/api/itens') {
        $controller = new ItemController();
        if ($method === 'GET') {
            $controller->index();
        }
        if ($method === 'POST') {
            $controller->store();
        }
        ResponseService::error('Método HTTP não permitido para /api/itens.', 405);
    }

    if (preg_match('#^/api/itens/(\d+)$#', $path, $matches)) {
        $id = (int) $matches[1];
        $controller = new ItemController();
        if ($method === 'GET') {
            $controller->show($id);
        }
        if ($method === 'PUT' || $method === 'PATCH') {
            $controller->update($id);
        }
        if ($method === 'DELETE') {
            $controller->destroy($id);
        }
        ResponseService::error("Método HTTP não permitido para /api/itens/{$id}.", 405);
    }

    // CRUD Serviços (/api/servicos and /api/servicos/{id})
    if ($path === '/api/servicos') {
        $controller = new ServicoController();
        if ($method === 'GET') {
            $controller->index();
        }
        if ($method === 'POST') {
            $controller->store();
        }
        ResponseService::error('Método HTTP não permitido para /api/servicos.', 405);
    }

    if (preg_match('#^/api/servicos/(\d+)$#', $path, $matches)) {
        $id = (int) $matches[1];
        $controller = new ServicoController();
        if ($method === 'GET') {
            $controller->show($id);
        }
        if ($method === 'PUT' || $method === 'PATCH') {
            $controller->update($id);
        }
        if ($method === 'DELETE') {
            $controller->destroy($id);
        }
        ResponseService::error("Método HTTP não permitido para /api/servicos/{$id}.", 405);
    }

    // Chatbot Logs (/api/chat-logs)
    if ($path === '/api/chat-logs') {
        $controller = new ChatLogController();
        if ($method === 'GET') {
            $controller->index();
        }
        if ($method === 'POST') {
            $controller->store($authUser);
        }
        ResponseService::error('Método HTTP não permitido para /api/chat-logs.', 405);
    }

    ResponseService::error("Rota não encontrada: {$method} {$path}", 404);
} catch (Throwable $e) {
    ResponseService::error(
        'Erro interno no servidor PHP.',
        500,
        ['exception' => $e->getMessage()]
    );
}
