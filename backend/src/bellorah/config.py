from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    cookie_secure: bool = True
    # Ligue só atrás de um proxy que escreva X-Forwarded-For (ver ratelimit.py).
    client_ip_behind_proxy: bool = False

    # WhatsApp. Sem estas variáveis a API sobe, mas o webhook e a conexão ficam desligados.
    whatsapp_app_secret: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_api_version: str = ""
    encryption_key: str = ""
    redis_url: str = ""

    # Assistente de IA (decisões 0002 e 0011). Sem a chave, a conversa fica só com botões.
    anthropic_api_key: str = ""
    ai_model: str = "claude-haiku-5-5"
    ai_daily_limit: int = 300  # pedidos ao modelo por salão, por dia
    ai_daily_limit_per_phone: int = 30
    # Sinal por Pix: domínio do e-mail substituto enviado ao Mercado Pago.
    # Só muda nos testes, para apontar para um substituto.
    mercadopago_api_url: str = "https://api.mercadopago.com"
    pix_payer_domain: str = "clientes.bellorah.example.com"
    groq_api_key: str = ""  # transcrição de áudio
    transcription_model: str = "whisper-large-v3-turbo"

    # Endereço do painel, usado nos links enviados por e-mail.
    public_url: str = "http://127.0.0.1:3001"

    # E-mail (recuperação de senha). Sem SMTP_HOST a recuperação fica desligada.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_tls: bool = True
    email_from: str = "Bellorah <nao-responda@bellorah.example.com>"
