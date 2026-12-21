-- VerdictReason P2 Migration: User-Isolated Saved Research, History, and Collections
-- Status: PREPARED_FOR_REVIEW (NOT_DEPLOYED — requires authorized DBA execution in Supabase)

CREATE TABLE IF NOT EXISTS public.saved_research (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    query TEXT NOT NULL CHECK (char_length(trim(query)) > 0),
    filters JSONB NOT NULL DEFAULT '{}'::jsonb,
    response JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_saved_research_user_created
    ON public.saved_research (user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.research_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    query TEXT NOT NULL CHECK (char_length(trim(query)) > 0),
    filters JSONB NOT NULL DEFAULT '{}'::jsonb,
    result_count INTEGER NOT NULL DEFAULT 0 CHECK (result_count >= 0),
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_research_history_user_created
    ON public.research_history (user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.collections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    name TEXT NOT NULL CHECK (char_length(trim(name)) BETWEEN 1 AND 120),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_collections_user_created
    ON public.collections (user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS public.collection_items (
    collection_id UUID NOT NULL REFERENCES public.collections(id) ON DELETE CASCADE,
    saved_id UUID NOT NULL REFERENCES public.saved_research(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (collection_id, saved_id)
);

CREATE INDEX IF NOT EXISTS idx_collection_items_saved
    ON public.collection_items (saved_id);

-- Row Level Security (RLS)
ALTER TABLE public.saved_research ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.research_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.collections ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.collection_items ENABLE ROW LEVEL SECURITY;

-- saved_research policies
CREATE POLICY saved_research_select_own ON public.saved_research
    FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY saved_research_insert_own ON public.saved_research
    FOR INSERT WITH CHECK (auth.uid() = user_id);
CREATE POLICY saved_research_delete_own ON public.saved_research
    FOR DELETE USING (auth.uid() = user_id);

-- research_history policies
CREATE POLICY research_history_select_own ON public.research_history
    FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY research_history_insert_own ON public.research_history
    FOR INSERT WITH CHECK (auth.uid() = user_id);
CREATE POLICY research_history_delete_own ON public.research_history
    FOR DELETE USING (auth.uid() = user_id);

-- collections policies
CREATE POLICY collections_select_own ON public.collections
    FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY collections_insert_own ON public.collections
    FOR INSERT WITH CHECK (auth.uid() = user_id);
CREATE POLICY collections_update_own ON public.collections
    FOR UPDATE USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);
CREATE POLICY collections_delete_own ON public.collections
    FOR DELETE USING (auth.uid() = user_id);

-- collection_items policies (ownership verified through parent collection and saved item)
CREATE POLICY collection_items_select_own ON public.collection_items
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM public.collections c
            WHERE c.id = collection_id AND c.user_id = auth.uid()
        )
    );
CREATE POLICY collection_items_insert_own ON public.collection_items
    FOR INSERT WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.collections c
            WHERE c.id = collection_id AND c.user_id = auth.uid()
        )
        AND EXISTS (
            SELECT 1 FROM public.saved_research s
            WHERE s.id = saved_id AND s.user_id = auth.uid()
        )
    );
CREATE POLICY collection_items_delete_own ON public.collection_items
    FOR DELETE USING (
        EXISTS (
            SELECT 1 FROM public.collections c
            WHERE c.id = collection_id AND c.user_id = auth.uid()
        )
    );
