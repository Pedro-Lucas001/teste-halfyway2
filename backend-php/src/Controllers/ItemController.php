<?php

declare(strict_types=1);

namespace App\Controllers;

use App\Config\Database;
use App\Services\ResponseService;
use PDO;

class ItemController
{
    private PDO $pdo;

    public function __construct()
    {
        $this->pdo = Database::getConnection();
    }

    public function index(): never
    {
        $search = trim((string) ($_GET['search'] ?? ''));
        $categoria = trim((string) ($_GET['categoria'] ?? ''));

        $conditions = [];
        $params = [];

        if ($search !== '') {
            $conditions[] = '(LOWER(nome) LIKE :search OR LOWER(descricao) LIKE :search OR LOWER(categoria) LIKE :search)';
            $params[':search'] = '%' . mb_strtolower($search, 'UTF-8') . '%';
        }

        if ($categoria !== '' && strtoupper($categoria) !== 'TODAS') {
            $conditions[] = 'LOWER(categoria) = :categoria';
            $params[':categoria'] = mb_strtolower($categoria, 'UTF-8');
        }

        $sql = 'SELECT id, nome, descricao, categoria, quantidade, preco, criado_em FROM itens';
        if (!empty($conditions)) {
            $sql .= ' WHERE ' . implode(' AND ', $conditions);
        }
        $sql .= ' ORDER BY id DESC';

        $stmt = $this->pdo->prepare($sql);
        $stmt->execute($params);
        $rows = array_map([$this, 'normalizeItem'], $stmt->fetchAll());

        ResponseService::json($rows, 200);
    }

    public function show(int $id): never
    {
        $item = $this->findById($id);
        if (!$item) {
            ResponseService::error("Item #{$id} não encontrado.", 404);
        }

        ResponseService::json($item, 200);
    }

    public function store(): never
    {
        $body = ResponseService::getJsonBody();
        $nome = trim((string) ($body['nome'] ?? ''));
        $descricao = trim((string) ($body['descricao'] ?? ''));
        $categoria = trim((string) ($body['categoria'] ?? 'Geral'));
        if ($categoria === '') {
            $categoria = 'Geral';
        }

        $quantidade = isset($body['quantidade']) ? (int) $body['quantidade'] : 0;
        $preco = isset($body['preco']) ? (float) $body['preco'] : 0.0;

        $errors = [];
        if ($nome === '') {
            $errors['nome'] = 'O nome do item é obrigatório.';
        }
        if ($quantidade < 0) {
            $errors['quantidade'] = 'A quantidade não pode ser negativa.';
        }
        if ($preco < 0) {
            $errors['preco'] = 'O preço não pode ser negativo.';
        }

        if (!empty($errors)) {
            ResponseService::error('Dados inválidos para criação de item.', 422, $errors);
        }

        $stmt = $this->pdo->prepare(
            'INSERT INTO itens (nome, descricao, categoria, quantidade, preco)
             VALUES (:nome, :descricao, :categoria, :quantidade, :preco)'
        );
        $stmt->execute([
            ':nome' => $nome,
            ':descricao' => $descricao,
            ':categoria' => $categoria,
            ':quantidade' => $quantidade,
            ':preco' => round($preco, 2),
        ]);

        $createdId = (int) $this->pdo->lastInsertId();
        $created = $this->findById($createdId);

        ResponseService::json($created, 201);
    }

    public function update(int $id): never
    {
        $existing = $this->findById($id);
        if (!$existing) {
            ResponseService::error("Item #{$id} não encontrado.", 404);
        }

        $body = ResponseService::getJsonBody();

        $nome = array_key_exists('nome', $body) ? trim((string) $body['nome']) : $existing['nome'];
        $descricao = array_key_exists('descricao', $body) ? trim((string) $body['descricao']) : $existing['descricao'];
        $categoria = array_key_exists('categoria', $body) ? trim((string) $body['categoria']) : $existing['categoria'];
        if ($categoria === '') {
            $categoria = 'Geral';
        }
        $quantidade = array_key_exists('quantidade', $body) ? (int) $body['quantidade'] : (int) $existing['quantidade'];
        $preco = array_key_exists('preco', $body) ? (float) $body['preco'] : (float) $existing['preco'];

        $errors = [];
        if ($nome === '') {
            $errors['nome'] = 'O nome do item é obrigatório.';
        }
        if ($quantidade < 0) {
            $errors['quantidade'] = 'A quantidade não pode ser negativa.';
        }
        if ($preco < 0) {
            $errors['preco'] = 'O preço não pode ser negativo.';
        }

        if (!empty($errors)) {
            ResponseService::error('Dados inválidos para atualização do item.', 422, $errors);
        }

        $stmt = $this->pdo->prepare(
            'UPDATE itens
             SET nome = :nome, descricao = :descricao, categoria = :categoria, quantidade = :quantidade, preco = :preco
             WHERE id = :id'
        );
        $stmt->execute([
            ':nome' => $nome,
            ':descricao' => $descricao,
            ':categoria' => $categoria,
            ':quantidade' => $quantidade,
            ':preco' => round($preco, 2),
            ':id' => $id,
        ]);

        $updated = $this->findById($id);
        ResponseService::json($updated, 200);
    }

    public function destroy(int $id): never
    {
        $existing = $this->findById($id);
        if (!$existing) {
            ResponseService::error("Item #{$id} não encontrado.", 404);
        }

        $stmt = $this->pdo->prepare('DELETE FROM itens WHERE id = :id');
        $stmt->execute([':id' => $id]);

        ResponseService::json([
            'message' => 'Item excluído com sucesso.',
            'deleted_id' => $id,
            'deleted_item' => $existing,
        ], 200);
    }

    private function findById(int $id): ?array
    {
        $stmt = $this->pdo->prepare('SELECT id, nome, descricao, categoria, quantidade, preco, criado_em FROM itens WHERE id = :id LIMIT 1');
        $stmt->execute([':id' => $id]);
        $row = $stmt->fetch();

        return $row ? $this->normalizeItem($row) : null;
    }

    private function normalizeItem(array $row): array
    {
        return [
            'id' => (int) $row['id'],
            'nome' => (string) $row['nome'],
            'descricao' => (string) ($row['descricao'] ?? ''),
            'categoria' => (string) ($row['categoria'] ?? 'Geral'),
            'quantidade' => (int) $row['quantidade'],
            'preco' => (float) $row['preco'],
            'criado_em' => (string) $row['criado_em'],
        ];
    }
}
