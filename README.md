# Open Finance Orders API

Mínimo Produto Viável de uma API REST para gerenciamento de pedidos, construída com Python através do Django REST Framework, banco de dados relacional com PostgreSQL e Docker para execução isolada em container.

O projeto foi desenhado como um monólito modular com transactional outbox. A API principal roda em Docker em `localhost`; a mensageria, AWS, observabilidade, segurança e evolução para microsserviços estão documentadas como proposta arquitetural para os próximos passos.

## Recursos do projeto

- `POST /orders/` criação de pedidos com itens e preço total.
- `GET /orders/{id}/` consulta de pedido.
- `PATCH /orders/{id}/status/` atualiza status da transação.
- `GET /orders/` lista pedidos com paginação e filtros opcionais por `status`, `customer`, `start_date`, `end_date` e `period`.
- Modelos `Order`, `OrderItem` e `OutboxEvent`.
- Camada de serviço para criação de pedidos e atualização de status.
- `transaction.atomic()` envolvendo pedido, itens e evento outbox.
- Testes automatizados para os principais fluxos da API.
- Simulação local de publicação/processamento de eventos outbox.
- Documentação de arquitetura, mensageria, AWS, observabilidade, banco, testes, segurança e uso responsável de IA.

## Decisões técnicas

- **Django REST Framework**: acelera a entrega de uma API validada, testável e fácil de evoluir.
- **PostgreSQL**: banco relacional adequado para pedidos, itens, filtros e consistência transacional.
- **Monólito modular**: reduz complexidade inicial sem impedir futura extração para microsserviços.
- **Transactional outbox**: registra eventos de domínio na mesma transação da criação do pedido, evitando perda de evento após commit.
- **Processamento assíncrono planejado**: e-mail, estoque e analytics devem consumir eventos via RabbitMQ localmente ou SNS/SQS em AWS.

## Execução com Docker

Suba a API e o PostgreSQL:

```bash
docker compose up --build
```

A API ficará disponível em:

```text
http://127.0.0.1:8000/
```

Para parar os containers:

```bash
docker compose down
```

Para remover também o volume do PostgreSQL e começar com banco limpo:

```bash
docker compose down -v
```

## Testes

Execute os testes dentro do container:

```bash
docker compose run --rm api pytest -q
```

A cobertura atual garante:

- criação de pedido;
- criação de evento outbox junto com o pedido;
- consulta por id;
- atualização de status;
- rejeição de transição inválida;
- listagem paginada com filtros por status, cliente e período;
- rejeição de payload inválido;
- simulação de publicação/processamento de outbox.

## Exemplos de uso

Criar pedido:

```bash
curl.exe -X POST http://127.0.0.1:8000/orders/ `
  -H "Content-Type: application/json" `
  -d "{\"customer\":\"Acme\",\"items\":[{\"product_name\":\"Keyboard\",\"quantity\":2,\"unit_price\":\"10.00\"},{\"product_name\":\"Mouse\",\"quantity\":1,\"unit_price\":\"5.50\"}]}"
```

Consultar pedido:

```bash
curl.exe http://127.0.0.1:8000/orders/1/
```

Atualizar status:

```bash
curl.exe -X PATCH http://127.0.0.1:8000/orders/1/status/ `
  -H "Content-Type: application/json" `
  -d "{\"status\":\"confirmed\"}"
```

Listar com filtros:

```bash
curl.exe "http://127.0.0.1:8000/orders/?status=pending&customer=Acme&start_date=2026-07-01&end_date=2026-07-09"
```

A resposta da listagem usa paginação do DRF:

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": []
}
```

## Outbox local

Ao criar um pedido, a API grava um evento `order.created` em `OutboxEvent` dentro da mesma transação do pedido.

Para simular publicação e consumidores locais:

```bash
docker compose exec api python manage.py publish_outbox_events
```

Para apenas marcar eventos como publicados, sem simular consumidores:

```bash
docker compose exec api python manage.py publish_outbox_events --skip-local-processing
```

Em produção, esse fluxo evoluirá para um worker publicando em SNS/SQS ou RabbitMQ, com retries, DLQ e consumidores idempotentes para e-mail, estoque e analytics.

## Arquitetura atual

O estado atual do projeto é um MVP executável com API Django REST Framework, PostgreSQL via Docker, testes automatizados e uma implementação básica do transactional outbox.

```mermaid
flowchart TD
    Client[Cliente / API Consumer<br/>Postman, Insomnia, Browser, App ou sistema externo]
    API[Django REST API<br/>Django + Django REST Framework]
    DB[(PostgreSQL<br/>Docker Compose)]
    Outbox[(Outbox Events<br/>Tabela transacional)]
    Tests[Testes Automatizados<br/>Pytest]

    Client --> API
    API --> DB
    API --> Outbox
    Tests --> API
```

A organização interna separa responsabilidades para evitar concentrar regra de negócio nas views:

```mermaid
flowchart TD
    Client[Cliente / API Consumer]
    Views[API Layer<br/>Views / ViewSets / URLs]
    Serializers[Serialization Layer<br/>Serializers / Validação]
    Services[Service Layer<br/>Regras de negócio]
    Models[Domain/Persistence Models<br/>Order / OrderItem / OutboxEvent]
    DB[(PostgreSQL)]
    Tests[Testes<br/>API e integração]

    Client --> Views
    Views --> Serializers
    Views --> Services
    Services --> Models
    Models --> DB
    Tests --> Services
    Tests --> Views
```

Fluxo atual de criação de pedido:

```mermaid
sequenceDiagram
    participant Client as Cliente / API Consumer
    participant API as Django REST API
    participant DB as PostgreSQL
    participant Outbox as Outbox Events

    Client->>API: POST /orders/
    API->>API: Validar payload
    API->>API: Calcular valor total
    API->>DB: BEGIN transaction
    API->>DB: Salvar Order
    API->>DB: Salvar OrderItems
    API->>Outbox: Salvar evento order.created
    API->>DB: COMMIT transaction
    API-->>Client: 201 Created
```

## Próximos passos

A evolução ideal para atender um cenário produtivo em nuvem é evoluir o outbox local em um publisher real, adicionar broker, consumidores, observabilidade e mais controles de segurança.

```mermaid
flowchart LR
    A[MVP Atual<br/>Django + DRF + PostgreSQL]
    B[Outbox Transacional<br/>Eventos persistidos]
    C[Worker de Publicação<br/>Retry + Backoff]
    D[Mensageria Assíncrona<br/>RabbitMQ ou SNS/SQS]
    E[AWS Produção<br/>ECS, RDS, ALB, CloudWatch]
    F[Microsserviços<br/>Serviços e bancos por domínio]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
```

Arquitetura proposta em AWS:

```mermaid
flowchart TD
    Client[Cliente / API Consumer]
    Route53[Route 53<br/>DNS]
    WAF[AWS WAF<br/>Proteção contra ataques comuns]
    ALB[Application Load Balancer<br/>Balanceamento + Health Checks]
    API[ECS Fargate<br/>Containers Django API]
    RDS[(Amazon RDS PostgreSQL<br/>Multi-AZ)]
    Worker[ECS Fargate Worker<br/>Outbox Publisher]
    SNS[Amazon SNS Topic<br/>order.created]
    SQS_Email[SQS Queue<br/>email-service]
    SQS_Stock[SQS Queue<br/>stock-service]
    SQS_Analytics[SQS Queue<br/>analytics-service]
    DLQ_Email[DLQ<br/>Email]
    DLQ_Stock[DLQ<br/>Stock]
    DLQ_Analytics[DLQ<br/>Analytics]
    Secrets[Secrets Manager<br/>Credenciais e segredos]
    CloudWatch[CloudWatch<br/>Logs, métricas e alertas]
    Tracing[OpenTelemetry / AWS X-Ray<br/>Distributed tracing]

    Client --> Route53 --> WAF --> ALB --> API
    API --> RDS
    API --> Secrets
    API --> CloudWatch
    API --> Tracing
    RDS --> Worker
    Worker --> SNS
    SNS --> SQS_Email --> DLQ_Email
    SNS --> SQS_Stock --> DLQ_Stock
    SNS --> SQS_Analytics --> DLQ_Analytics
```

Observabilidade proposta:

```mermaid
flowchart TD
    API[Django REST API]
    Worker[Outbox Worker]
    Broker[Broker / Filas]
    DB[(PostgreSQL)]
    Logs[Logs Estruturados<br/>request_id, order_id, event_id]
    Metrics[Métricas<br/>latência, erros, throughput, backlog]
    Tracing[Tracing<br/>OpenTelemetry / X-Ray]
    Dashboards[Dashboards<br/>CloudWatch / Grafana]
    Alerts[Alertas<br/>erro alto, latência alta, DLQ, backlog]

    API --> DB
    API --> Logs
    API --> Metrics
    API --> Tracing
    Worker --> Broker
    Worker --> Logs
    Worker --> Metrics
    Worker --> Tracing
    Broker --> Metrics
    Logs --> Dashboards
    Metrics --> Dashboards
    Tracing --> Dashboards
    Dashboards --> Alerts
```

Fluxo Git e CI/CD sugeridos:

```mermaid
flowchart LR
    Dev[Branch de feature<br/>feature/*]
    PR[Pull Request<br/>revisão + checks]
    CI[CI<br/>lint, testes, build, scan]
    Main[main<br/>código aprovado]
    Image[ECR<br/>imagem versionada]
    Deploy[CD<br/>deploy ECS Fargate]
    Monitor[Monitoramento<br/>CloudWatch / X-Ray]

    Dev --> PR
    PR --> CI
    CI --> Main
    Main --> Image
    Image --> Deploy
    Deploy --> Monitor
```

Em uma evolução real, eu trabalharia com branches curtas, pull request obrigatório e pipeline executando testes automatizados, build da imagem Docker e verificações de segurança antes do merge. Após aprovação na `main`, a esteira publicaria a imagem no ECR e faria deploy em ECS Fargate, mantendo rollback por versão de imagem e rastreabilidade entre commit, imagem e release.

Também manteria commits pequenos e semânticos para facilitar revisão, rollback e rastreabilidade entre alteração, teste, imagem Docker e deploy.

Melhorias práticas para aproximar o MVP de produção:

- autenticar e autorizar a API;
- adicionar chave de idempotência em `POST /orders`;
- transformar o publisher local em worker com retry/backoff;
- integrar RabbitMQ local ou SNS/SQS em ambiente AWS;
- adicionar endpoint de health check;
- instrumentar logs estruturados, métricas e tracing;
- criar testes de contrato e testes de carga;
- criar pipeline CI/CD com lint, testes, build, scan de dependências e deploy versionado;
- provisionar infraestrutura com Terraform;
- aplicar estratégia de particionamento/arquivamento para alto volume histórico.

## Documentação

- [Respostas do teste técnico](docs/Teste%20Te%CC%81cnico_Open_Respostas.docx)
- [Enunciado do desafio](docs/Teste%20Te%CC%81cnico_Open_Sugestao.docx)
