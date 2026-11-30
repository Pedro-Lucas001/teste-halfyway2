<?php

declare(strict_types=1);

namespace App\Controllers;

use App\Config\Database;
use App\Services\ResponseService;
use PDO;

class ChatLogController
{
    private PDO $pdo;

    public function __construct()
    {
        $this->pdo = Database::getConnection();
    }

    public function index(): never
    {
        $sessionId = trim((string) ($_GET['session_id'] ?? ''));
        $limit = isset($_GET['limit']) ? (int) $_GET['limit'] : 50;
        if ($limit < 1 || $limit > 200) {
            $limit = 50;
        }

        if ($sessionId !== '') {
            $stmt = $this->pdo->prepare(
                'SELECT id, session_id, user_id, prompt_usuario, intencao_detectada, acao_executada, resposta_bot, timestamp
                 FROM chat_logs
                 WHERE session_id = :session_id
                 ORDER BY id DESC
                 LIMIT :limit'
            );
            $stmt->bindValue(':session_id', $sessionId, PDO::PARAM_STR);
            $stmt->bindValue(':limit', $limit, PDO::PARAM_INT);
            $stmt->execute();
        } else {
            $stmt = $this->pdo->prepare(
                'SELECT id, session_id, user_id, prompt_usuario, intencao_detectada, acao_executada, resposta_bot, timestamp
                 FROM chat_logs
                 ORDER BY id DESC
                 LIMIT :limit'
            );
            $stmt->bindValue(':limit', $limit, PDO::PARAM_INT);
            $stmt->execute();
        }

        $rows = array_map([$this, 'normalizeLog'], $stmt->fetchAll());
        ResponseService::json($rows, 200);
    }

    public function store(array $authUser): never
    {
        $body = ResponseService::getJsonBody();
        $sessionId = trim((string) ($body['session_id'] ?? 'default-session'));
        $userId = isset($body['user_id']) && $body['user_id'] !== null
            ? (int) $body['user_id']
            : (int) ($authUser['user_id'] ?? $authUser['sub'] ?? 0);
        $promptUsuario = trim((string) ($body['prompt_usuario'] ?? ''));
        $intencaoDetectada = trim((string) ($body['intencao_detectada'] ?? ''));
        $acaoExecutada = trim((string) ($body['acao_executada'] ?? ''));
        $respostaBot = trim((string) ($body['resposta_bot'] ?? ''));

        if ($promptUsuario === '' || $respostaBot === '') {
            ResponseService::error('Os campos prompt_usuario e resposta_bot são obrigatórios.', 422);
        }

        $stmt = $this->pdo->prepare(
            'INSERT INTO chat_logs (session_id, user_id, prompt_usuario, intencao_detectada, acao_executada, resposta_bot)
             VALUES (:session_id, :user_id, :prompt_usuario, :intencao_detectada, :acao_executada, :resposta_bot)'
        );
        $stmt->execute([
            ':session_id' => $sessionId,
            ':user_id' => $userId > 0 ? $userId : null,
            ':prompt_usuario' => $promptUsuario,
            ':intencao_detectada' => $intencaoDetectada,
            ':acao_executada' => $acaoExecutada,
            ':resposta_bot' => $respostaBot,
        ]);

        $createdId = (int) $this->pdo->lastInsertId();
        $fetch = $this->pdo->prepare(
            'SELECT id, session_id, user_id, prompt_usuario, intencao_detectada, acao_executada, resposta_bot, timestamp
             FROM chat_logs WHERE id = :id LIMIT 1'
        );
        $fetch->execute([':id' => $createdId]);
        $row = $fetch->fetch();

        ResponseService::json($this->normalizeLog($row), 201);
    }

    private function normalizeLog(array $row): array
    {
        return [
            'id' => (int) $row['id'],
            'session_id' => (string) $row['session_id'],
            'user_id' => $row['user_id'] !== null ? (int) $row['user_id'] : null,
            'prompt_usuario' => (string) $row['prompt_usuario'],
            'intencao_detectada' => (string) ($row['intencao_detectada'] ?? ''),
            'acao_executada' => (string) ($row['acao_executada'] ?? ''),
            'resposta_bot' => (string) $row['resposta_bot'],
            'timestamp' => (string) $row['timestamp'],
        ];
    }
}
