<?php

declare(strict_types=1);

namespace App\Config;

use PDO;

class Database
{
    private static ?PDO $connection = null;

    public static function getConnection(): PDO
    {
        if (self::$connection !== null) {
            return self::$connection;
        }

        $dbPath = getenv('SQLITE_DB_PATH');
        if ($dbPath === false || $dbPath === '') {
            $dbPath = dirname(__DIR__, 2) . '/database.sqlite';
        }

        $dir = dirname($dbPath);
        if (!is_dir($dir)) {
            mkdir($dir, 0775, true);
        }

        $pdo = new PDO('sqlite:' . $dbPath);
        $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
        $pdo->setAttribute(PDO::ATTR_DEFAULT_FETCH_MODE, PDO::FETCH_ASSOC);
        $pdo->setAttribute(PDO::ATTR_EMULATE_PREPARES, false);

        $pdo->exec('PRAGMA foreign_keys = ON;');
        $pdo->exec('PRAGMA journal_mode = WAL;');
        $pdo->exec('PRAGMA busy_timeout = 5000;');

        self::$connection = $pdo;
        self::initializeSchema($pdo);
        self::seedInitialData($pdo);

        return self::$connection;
    }

    private static function initializeSchema(PDO $pdo): void
    {
        $pdo->exec(
            'CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT "ADMIN",
                criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
            )'
        );

        $pdo->exec(
            'CREATE TABLE IF NOT EXISTS itens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                descricao TEXT DEFAULT "",
                categoria TEXT DEFAULT "Geral",
                quantidade INTEGER NOT NULL DEFAULT 0,
                preco REAL NOT NULL DEFAULT 0.0,
                criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
            )'
        );

        $pdo->exec(
            'CREATE TABLE IF NOT EXISTS servicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL,
                descricao TEXT DEFAULT "",
                valor_hora REAL NOT NULL DEFAULT 0.0,
                duracao_estimada TEXT DEFAULT "1h",
                status TEXT NOT NULL DEFAULT "ATIVO" CHECK(status IN ("ATIVO", "INATIVO")),
                criado_em DATETIME DEFAULT CURRENT_TIMESTAMP
            )'
        );

        $pdo->exec(
            'CREATE TABLE IF NOT EXISTS chat_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                user_id INTEGER,
                prompt_usuario TEXT NOT NULL,
                intencao_detectada TEXT DEFAULT "",
                acao_executada TEXT DEFAULT "",
                resposta_bot TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )'
        );
    }

    private static function seedInitialData(PDO $pdo): void
    {
        $userCount = (int) $pdo->query('SELECT COUNT(*) FROM users')->fetchColumn();
        if ($userCount === 0) {
            $stmt = $pdo->prepare(
                'INSERT INTO users (nome, email, password_hash, role) VALUES (:nome, :email, :password_hash, :role)'
            );
            $stmt->execute([
                ':nome' => 'Administrador do Sistema',
                ':email' => 'admin@sistema.com',
                ':password_hash' => password_hash('Admin@123', PASSWORD_BCRYPT),
                ':role' => 'ADMIN',
            ]);
        }

        $itensCount = (int) $pdo->query('SELECT COUNT(*) FROM itens')->fetchColumn();
        if ($itensCount === 0) {
            $seedItens = [
                [
                    'nome' => 'Teclado Mecânico RGB Switch Brown',
                    'descricao' => 'Teclado mecânico ABNT2 com retroiluminação e estrutura em alumínio.',
                    'categoria' => 'Periféricos',
                    'quantidade' => 18,
                    'preco' => 289.90,
                ],
                [
                    'nome' => 'Monitor Ultrawide 29" IPS',
                    'descricao' => 'Monitor Full HD 2560x1080 com taxa de 75Hz e entrada HDMI/DisplayPort.',
                    'categoria' => 'Monitores',
                    'quantidade' => 3,
                    'preco' => 1199.00,
                ],
                [
                    'nome' => 'SSD NVMe M.2 1TB Gen4',
                    'descricao' => 'Armazenamento de alta velocidade com leitura de até 5000 MB/s.',
                    'categoria' => 'Armazenamento',
                    'quantidade' => 12,
                    'preco' => 429.50,
                ],
                [
                    'nome' => 'Switch Gigabit 8 Portas',
                    'descricao' => 'Switch gerenciável de mesa para redes corporativas de alta performance.',
                    'categoria' => 'Redes',
                    'quantidade' => 2,
                    'preco' => 215.00,
                ],
                [
                    'nome' => 'Webcam Full HD 1080p Corporativa',
                    'descricao' => 'Webcam com microfone duplo com redução de ruído e foco automático.',
                    'categoria' => 'Periféricos',
                    'quantidade' => 9,
                    'preco' => 185.00,
                ],
            ];

            $stmt = $pdo->prepare(
                'INSERT INTO itens (nome, descricao, categoria, quantidade, preco)
                 VALUES (:nome, :descricao, :categoria, :quantidade, :preco)'
            );
            foreach ($seedItens as $item) {
                $stmt->execute([
                    ':nome' => $item['nome'],
                    ':descricao' => $item['descricao'],
                    ':categoria' => $item['categoria'],
                    ':quantidade' => $item['quantidade'],
                    ':preco' => $item['preco'],
                ]);
            }
        }

        $servicosCount = (int) $pdo->query('SELECT COUNT(*) FROM servicos')->fetchColumn();
        if ($servicosCount === 0) {
            $seedServicos = [
                [
                    'titulo' => 'Manutenção Preventiva de Estações',
                    'descricao' => 'Limpeza interna, troca de pasta térmica, diagnóstico de SSD/RAM e atualização de firmware.',
                    'valor_hora' => 110.00,
                    'duracao_estimada' => '2h',
                    'status' => 'ATIVO',
                ],
                [
                    'titulo' => 'Consultoria em Arquitetura Cloud',
                    'descricao' => 'Análise de infraestrutura, observabilidade, segurança e otimização de custos em nuvem.',
                    'valor_hora' => 220.00,
                    'duracao_estimada' => '4h',
                    'status' => 'ATIVO',
                ],
                [
                    'titulo' => 'Configuração de Rede e Firewall',
                    'descricao' => 'Segmentação de VLANs, VPN corporativa e políticas de segurança perimetral.',
                    'valor_hora' => 165.00,
                    'duracao_estimada' => '3h',
                    'status' => 'ATIVO',
                ],
                [
                    'titulo' => 'Migração de Servidores Legados',
                    'descricao' => 'Planejamento e execução de migração controlada de sistemas antigos.',
                    'valor_hora' => 190.00,
                    'duracao_estimada' => '6h',
                    'status' => 'INATIVO',
                ],
            ];

            $stmt = $pdo->prepare(
                'INSERT INTO servicos (titulo, descricao, valor_hora, duracao_estimada, status)
                 VALUES (:titulo, :descricao, :valor_hora, :duracao_estimada, :status)'
            );
            foreach ($seedServicos as $servico) {
                $stmt->execute([
                    ':titulo' => $servico['titulo'],
                    ':descricao' => $servico['descricao'],
                    ':valor_hora' => $servico['valor_hora'],
                    ':duracao_estimada' => $servico['duracao_estimada'],
                    ':status' => $servico['status'],
                ]);
            }
        }
    }
}
