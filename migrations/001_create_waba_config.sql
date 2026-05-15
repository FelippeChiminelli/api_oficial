-- =====================================================================
-- Migration 001: Criação da tabela waba_config
-- =====================================================================
-- Tabela que guarda a configuração de cada número de WhatsApp conectado
-- via Meta Cloud API (Embedded Signup).
--
-- Uma empresa pode ter múltiplos números (uazapi e cloud_api convivem em
-- tabelas separadas). UNIQUE somente em phone_number_id, que é usado
-- para rotear webhooks futuros.
-- =====================================================================

CREATE TABLE IF NOT EXISTS public.waba_config (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    empresa_id uuid NOT NULL REFERENCES public.empresas(id) ON DELETE CASCADE,
    waba_id text NOT NULL,
    phone_number_id text NOT NULL,
    display_phone_number text,
    verified_name text,
    -- TODO: encriptar via pgcrypto/Supabase Vault em produção.
    access_token text NOT NULL,
    status text NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'disconnected', 'error')),
    connected_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT waba_config_phone_number_id_unique UNIQUE (phone_number_id)
);

CREATE INDEX IF NOT EXISTS idx_waba_config_empresa_id
    ON public.waba_config (empresa_id);

CREATE INDEX IF NOT EXISTS idx_waba_config_phone_number_id
    ON public.waba_config (phone_number_id);

-- =====================================================================
-- Trigger para manter updated_at sincronizado
-- =====================================================================
CREATE OR REPLACE FUNCTION public.set_waba_config_updated_at()
RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_waba_config_updated_at ON public.waba_config;
CREATE TRIGGER trg_waba_config_updated_at
    BEFORE UPDATE ON public.waba_config
    FOR EACH ROW
    EXECUTE FUNCTION public.set_waba_config_updated_at();

-- =====================================================================
-- Row Level Security
-- =====================================================================
ALTER TABLE public.waba_config ENABLE ROW LEVEL SECURITY;

-- SELECT: usuários só veem registros da própria empresa
DROP POLICY IF EXISTS waba_config_select_by_empresa ON public.waba_config;
CREATE POLICY waba_config_select_by_empresa
    ON public.waba_config
    FOR SELECT
    USING (
        empresa_id IN (
            SELECT empresa_id
            FROM public.profiles
            WHERE uuid = auth.uid()
        )
    );

-- UPDATE: idem
DROP POLICY IF EXISTS waba_config_update_by_empresa ON public.waba_config;
CREATE POLICY waba_config_update_by_empresa
    ON public.waba_config
    FOR UPDATE
    USING (
        empresa_id IN (
            SELECT empresa_id
            FROM public.profiles
            WHERE uuid = auth.uid()
        )
    )
    WITH CHECK (
        empresa_id IN (
            SELECT empresa_id
            FROM public.profiles
            WHERE uuid = auth.uid()
        )
    );

-- DELETE: idem (não é usado em produção — usamos status='disconnected')
DROP POLICY IF EXISTS waba_config_delete_by_empresa ON public.waba_config;
CREATE POLICY waba_config_delete_by_empresa
    ON public.waba_config
    FOR DELETE
    USING (
        empresa_id IN (
            SELECT empresa_id
            FROM public.profiles
            WHERE uuid = auth.uid()
        )
    );

-- INSERT: bloqueado para anon/authenticated; somente service role escreve
-- (não criamos política de INSERT — service role bypassa RLS).

COMMENT ON TABLE public.waba_config IS
    'Configuração de números WhatsApp conectados via Meta Cloud API (Embedded Signup).';
COMMENT ON COLUMN public.waba_config.access_token IS
    'Long-lived access token da Meta. TODO: encriptar com pgcrypto/Vault.';
COMMENT ON COLUMN public.waba_config.phone_number_id IS
    'Identificador único do número no Cloud API; usado para rotear webhooks.';
