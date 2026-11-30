<?php

declare(strict_types=1);

namespace App\Controllers;

use App\Config\Database;
use App\Services\JwtService;
use App\Services\ResponseService;
use PDO;

class AuthController
{
    private PDO $pdo;
    private JwtService $jwtService;

    public function __construct()
    {
        $this->pdo = Database::getConnection();
        $this->jwtService = new JwtService();
    }

    public function login(): never
    {
        $body = ResponseService::getJsonBody();
        $email = strtolower(trim((string) ($body['email'] ?? '')));
        $password = (string) ($body['password'] ?? '');

        if ($email === '' || $password === '') {
            ResponseService::error('Informe e-mail e senha para realizar o login.', 400);
        }

        $stmt = $this->pdo->prepare('SELECT id, nome, email, password_hash, role, criado_em FROM users WHERE LOWER(email) = :email LIMIT 1');
        $stmt->execute([':email' => $email]);
        $user = $stmt->fetch();

        if (!$user || !password_verify($password, (string) $user['password_hash'])) {
            ResponseService::error('E-mail ou senha inválidos. Verifique suas credenciais.', 401);
        }

        $token = $this->jwtService->generateToken([
            'sub' => (int) $user['id'],
            'user_id' => (int) $user['id'],
            'email' => $user['email'],
            'nome' => $user['nome'],
            'role' => $user['role'],
        ]);

        ResponseService::json([
            'token' => $token,
            'user' => [
                'id' => (int) $user['id'],
                'nome' => $user['nome'],
                'email' => $user['email'],
                'role' => $user['role'],
                'criado_em' => $user['criado_em'],
            ],
        ], 200);
    }

    public function me(array $authUser): never
    {
        $stmt = $this->pdo->prepare('SELECT id, nome, email, role, criado_em FROM users WHERE id = :id LIMIT 1');
        $stmt->execute([':id' => (int) ($authUser['user_id'] ?? $authUser['sub'] ?? 0)]);
        $user = $stmt->fetch();

        if (!$user) {
            ResponseService::error('Usuário não encontrado.', 404);
        }

        $user['id'] = (int) $user['id'];
        ResponseService::json(['user' => $user], 200);
    }
}
