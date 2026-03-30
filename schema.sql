CREATE TABLE IF NOT EXISTS mia_rooms (
    code TEXT PRIMARY KEY,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    host_id TEXT NOT NULL,
    idea_name TEXT NOT NULL,
    idea_description TEXT,
    status TEXT DEFAULT 'waiting',
    phase TEXT DEFAULT 'waiting',
    current_question INTEGER DEFAULT 0,
    final_submitted BOOLEAN DEFAULT FALSE,
    final_name TEXT,
    final_description TEXT,
    final_investment TEXT,
    final_confidence INTEGER,
    final_roi TEXT
);

CREATE TABLE IF NOT EXISTS mia_participants (
    id TEXT PRIMARY KEY,
    room_code TEXT NOT NULL REFERENCES mia_rooms(code) ON DELETE CASCADE,
    name TEXT NOT NULL,
    joined_at TIMESTAMPTZ DEFAULT NOW(),
    is_host BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS mia_solo_responses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    room_code TEXT NOT NULL REFERENCES mia_rooms(code) ON DELETE CASCADE,
    participant_id TEXT NOT NULL REFERENCES mia_participants(id),
    description TEXT,
    investment TEXT,
    confidence INTEGER,
    outcome_type TEXT,
    outcome_value TEXT,
    solo_complete BOOLEAN DEFAULT FALSE,
    submitted_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(room_code, participant_id)
);

CREATE TABLE IF NOT EXISTS mia_scrutiny (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    room_code TEXT NOT NULL REFERENCES mia_rooms(code) ON DELETE CASCADE,
    scrutinizer_id TEXT NOT NULL REFERENCES mia_participants(id),
    target_id TEXT NOT NULL REFERENCES mia_participants(id),
    answers JSONB DEFAULT '{}'::jsonb,
    complete BOOLEAN DEFAULT FALSE,
    submitted_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(room_code, scrutinizer_id)
);

CREATE TABLE IF NOT EXISTS mia_acceptances (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    room_code TEXT NOT NULL REFERENCES mia_rooms(code) ON DELETE CASCADE,
    participant_id TEXT NOT NULL REFERENCES mia_participants(id),
    accepted BOOLEAN NOT NULL,
    submitted_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(room_code, participant_id)
);

CREATE INDEX IF NOT EXISTS idx_mia_participants_room ON mia_participants (room_code);
CREATE INDEX IF NOT EXISTS idx_mia_solo_responses_room ON mia_solo_responses (room_code);
CREATE INDEX IF NOT EXISTS idx_mia_scrutiny_room ON mia_scrutiny (room_code);
CREATE INDEX IF NOT EXISTS idx_mia_acceptances_room ON mia_acceptances (room_code);

ALTER TABLE mia_rooms DISABLE ROW LEVEL SECURITY;
ALTER TABLE mia_participants DISABLE ROW LEVEL SECURITY;
ALTER TABLE mia_solo_responses DISABLE ROW LEVEL SECURITY;
ALTER TABLE mia_scrutiny DISABLE ROW LEVEL SECURITY;
ALTER TABLE mia_acceptances DISABLE ROW LEVEL SECURITY;

-- ─── Migrations (run against existing databases) ──────────────────────────────

ALTER TABLE mia_rooms ADD COLUMN IF NOT EXISTS phase TEXT DEFAULT 'waiting';
ALTER TABLE mia_rooms ADD COLUMN IF NOT EXISTS final_submitted BOOLEAN DEFAULT FALSE;
ALTER TABLE mia_rooms ADD COLUMN IF NOT EXISTS final_name TEXT;
ALTER TABLE mia_rooms ADD COLUMN IF NOT EXISTS final_description TEXT;
ALTER TABLE mia_rooms ADD COLUMN IF NOT EXISTS final_investment TEXT;
ALTER TABLE mia_rooms ADD COLUMN IF NOT EXISTS final_confidence INTEGER;
ALTER TABLE mia_rooms ADD COLUMN IF NOT EXISTS final_roi TEXT;

ALTER TABLE mia_solo_responses DROP COLUMN IF EXISTS ai_questions;
ALTER TABLE mia_solo_responses DROP COLUMN IF EXISTS ai_answers;

CREATE TABLE IF NOT EXISTS mia_scrutiny (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    room_code TEXT NOT NULL REFERENCES mia_rooms(code) ON DELETE CASCADE,
    scrutinizer_id TEXT NOT NULL REFERENCES mia_participants(id),
    target_id TEXT NOT NULL REFERENCES mia_participants(id),
    answers JSONB DEFAULT '{}'::jsonb,
    complete BOOLEAN DEFAULT FALSE,
    submitted_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(room_code, scrutinizer_id)
);

CREATE INDEX IF NOT EXISTS idx_mia_scrutiny_room ON mia_scrutiny (room_code);
ALTER TABLE mia_scrutiny DISABLE ROW LEVEL SECURITY;
