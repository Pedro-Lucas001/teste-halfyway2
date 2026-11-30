<?php

declare(strict_types=1);

namespace App\Controllers;

use App\Config\Database;
use App\Services\ResponseService;
use PDO;

class ServicoController
{
    private PDO $pdo;

    public function __construct()
    {
        $this->pdo = Database::getConnection();
    }

    public function index(): never
    {
        $search = trim((string) ($_GET['search'] ?? ''));
        $status = strtoupper(trim((string) ($_GET['status'] ?? '')));

        $conditions = [];
        $params = [];

        if ($search !== '') {
            $conditions[] = '(LOWER(titulo) LIKE :search OR LOWER(descricao) LIKE :search)';
            $params[':search'] = '%' . mb_strtolower($search, 'UTF-8') . '%';
        }

        if ($status === 'ATIVO' || $status === 'INATIVO') {
            $conditions[] = 'status = :status';
            $params[':status'] = $status;
        }

        $sql = 'SELECT id, titulo, descricao, valor_hora, duracao_estimada, status, criado_em FROM servicos';
        if (!empty($conditions)) {
            $sql .= ' WHERE ' . implode(' AND ', $conditions);
        }
        $sql .= ' ORDER BY id DESC';

        $stmt = $this->pdo->prepare($sql);
        $stmt->execute($params);
        $rows = array_map([$this, 'normalizeServico'], $stmt->fetchAll());

        ResponseService::json($rows, 200);
    }

    public function show(int $id): never
    {
        $servico = $this->findById($id);
        if (!$servico) {
            ResponseService::error("Serviço #{$id} não encontrado.", 404);
        }

        ResponseService::json($servico, 200);
    }

    public function store(): never
    {
        $body = ResponseService::getJsonBody();
        $titulo = trim((string) ($body['titulo'] ?? ''));
        $descricao = trim((string) ($body['descricao'] ?? ''));
        $valorHora = isset($body['valor_hora']) ? (float) $body['valor_hora'] : 0.0;
        $duracaoEstimada = trim((string) ($body['duracao_estimada'] ?? '1h'));
        if ($duracaoEstimada === '') {
            $duracaoEstimada = '1h';
        }
        $status = strtoupper(trim((string) ($body['status'] ?? 'ATIVO')));

        $errors = [];
        if ($titulo === '') {
            $errors['titulo'] = 'O título do serviço é obrigatório.';
        }
        if ($valorHora < 0) {
            $errors['valor_hora'] = 'O valor por hora não pode ser negativo.';
        }
        if (!in_array($status, ['ATIVO', 'INATIVO'], true)) {
            $errors['status'] = 'Status deve ser ATIVO ou INATIVO.';
        }

        if (!empty($errors)) {
            ResponseService::error('Dados inválidos para criação de serviço.', 422, $errors);
        }

        $stmt = $this->pdo->prepare(
            'INSERT INTO servicos (titulo, descricao, valor_hora, duracao_estimada, status)
             VALUES (:titulo, :descricao, :valor_hora, :duracao_estimada, :status)'
        );
        $stmt->execute([
            ':titulo' => $titulo,
            ':descricao' => $descricao,
            ':valor_hora' => round($valorHora, 2),
            ':duracao_estimada' => $duracaoEstimada,
            ':status' => $status,
        ]);

        $createdId = (int) $this->pdo->lastInsertId();
        $created = $this->findById($createdId);

        ResponseService::json($created, 201);
    }

    public function update(int $id): never
    {
        $existing = $this->findById($id);
        if (!$existing) {
            ResponseService::error("Serviço #{$id} não encontrado.", 404);
        }

        $body = ResponseService::getJsonBody();

        $titulo = array_key_exists('titulo', $body) ? trim((string) $body['titulo']) : $existing['titulo'];
        $descricao = array_key_exists('descricao', $body) ? trim((string) $body['descricao']) : $existing['descricao'];
        $valorHora = array_key_exists('valor_hora', $body) ? (float) $body['valor_hora'] : (float) $existing['valor_hora'];
        $duracaoEstimada = array_key_exists('duracao_estimada', $body)
            ? trim((string) $body['duracao_estimada'])
            : $existing['duracao_estimada'];
        if ($duracaoEstimada === '') {
            $duracaoEstimada = '1h';
        }
        $status = array_key_exists('status', $body)
            ? strtoupper(trim((string) $body['status']))
            : $existing['status'];

        $errors = [];
        if ($titulo === '') {
            $errors['titulo'] = 'O título do serviço é obrigatório.';
        }
        if ($valorHora < 0) {
            $errors['valor_hora'] = 'O valor por hora não pode ser negativo.';
        }
        if (!in_array($status, ['ATIVO', 'INATIVO'], true)) {
            $errors['status'] = 'Status deve ser ATIVO ou INATIVO.';
        }

        if (!empty($errors)) {
            ResponseService::error('Dados inválidos para atualização do serviço.', 422, $errors);
        }

        $stmt = $this->pdo->prepare(
            'UPDATE servicos
             SET titulo = :titulo, descricao = :descricao, valor_hora = :valor_hora, duracao_estimada = :duracao_estimada, status = :status
             WHERE id = :id'
        );
        $stmt->execute([
            ':titulo' => $titulo,
            ':descricao' => $descricao,
            ':valor_hora' => round($valorHora, 2),
            ':duracao_estimada' => $duracaoEstimada,
            ':status' => $status,
            ':id' => $id,
        ]);

        $updated = $this->findById($id);
        ResponseService::json($updated, 200);
    }

    public function destroy(int $id): never
    {
        $existing = $this->findById($id);
        if (!$existing) {
            ResponseService::error("Serviço #{$id} não encontrado.", 404);
        }

        $stmt = $this->pdo->prepare('DELETE FROM servicos WHERE id = :id');
        $stmt->execute([':id' => $id]);

        ResponseService::json([
            'message' => 'Serviço excluído com sucesso.',
            'deleted_id' => $id,
            'deleted_servico' => $existing,
        ], 200);
    }

    private function findById(int $id): ?array
    {
        $stmt = $this->pdo->prepare(
            'SELECT id, titulo, descricao, valor_hora, duracao_estimada, status, criado_em FROM servicos WHERE id = :id LIMIT 1'
        );
        $stmt->execute([':id' => $id]);
        $row = $stmt->fetch();

        return $row ? $this->normalizeServico($row) : null;
    }

    private function normalizeServico(array $row): array
    {
        return [
            'id' => (int) $row['id'],
            'titulo' => (string) $row['titulo'],
            'descricao' => (string) ($row['descricao'] ?? ''),
            'valor_hora' => (float) $row['valor_hora'],
            'duracao_estimada' => (string) ($row['duracao_estimada'] ?? '1h'),
            'status' => (string) $row['status'],
            'criado_em' => (string) $row['criado_em'],
        ];
    }
}
