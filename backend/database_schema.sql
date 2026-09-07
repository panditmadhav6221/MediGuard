-- ============================================================
-- MediGuard Database Schema + Auth Trigger + RLS + Seed Data
-- Execute this ENTIRE file in Supabase SQL Editor
-- ============================================================

-- ===========================
-- 0. CLEAN REBUILD (idempotent)
--    Drops prior tables + leftover custom enum types
-- ===========================

DROP TABLE IF EXISTS administration_records CASCADE;
DROP TABLE IF EXISTS alerts CASCADE;
DROP TABLE IF EXISTS verification_logs CASCADE;
DROP TABLE IF EXISTS prescriptions CASCADE;
DROP TABLE IF EXISTS patients CASCADE;
DROP TABLE IF EXISTS medicines CASCADE;
DROP TABLE IF EXISTS public.users CASCADE;

DO $$
DECLARE t TEXT;
BEGIN
  FOR t IN
    SELECT typname FROM pg_type ty
    JOIN pg_namespace ns ON ns.oid = ty.typnamespace
    WHERE ns.nspname = 'public' AND ty.typtype = 'e'
  LOOP
    EXECUTE format('DROP TYPE IF EXISTS public.%I CASCADE', t);
  END LOOP;
END $$;

-- ===========================
-- 1. TABLE CREATION
-- ===========================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- USERS (synced from auth.users via trigger)
CREATE TABLE IF NOT EXISTS users (
  id          UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  name        TEXT NOT NULL,
  email       TEXT UNIQUE NOT NULL,
  role        TEXT NOT NULL CHECK (role IN ('admin', 'doctor', 'nurse', 'staff')),
  ward        TEXT NOT NULL,
  created_at  TIMESTAMPTZ DEFAULT now()
);

-- PATIENTS
CREATE TABLE IF NOT EXISTS patients (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  patient_code  TEXT UNIQUE NOT NULL,
  name          TEXT NOT NULL,
  dob           DATE NOT NULL,
  gender        TEXT CHECK (gender IN ('MALE', 'FEMALE', 'OTHER')),
  ward          TEXT NOT NULL,
  bed_no        TEXT NOT NULL,
  allergies     TEXT[] DEFAULT '{}',
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- MEDICINES
CREATE TABLE IF NOT EXISTS medicines (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  medicine_code TEXT UNIQUE NOT NULL,
  name          TEXT NOT NULL,
  generic_name  TEXT NOT NULL,
  strength      TEXT NOT NULL,
  dosage_form   TEXT NOT NULL,
  manufacturer  TEXT,
  expiry_date   DATE NOT NULL,
  stock_qty     INTEGER DEFAULT 100,
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- PRESCRIPTIONS
CREATE TABLE IF NOT EXISTS prescriptions (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  patient_id    UUID NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
  medicine_id   UUID NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
  dosage        TEXT NOT NULL,
  frequency     TEXT NOT NULL,
  route         TEXT NOT NULL DEFAULT 'Oral',
  start_date    DATE NOT NULL DEFAULT CURRENT_DATE,
  end_date      DATE,
  prescribed_by UUID REFERENCES users(id),
  status        TEXT NOT NULL DEFAULT 'ACTIVE'
                CHECK (status IN ('ACTIVE', 'COMPLETED', 'DISCONTINUED', 'CANCELLED')),
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- VERIFICATION LOGS
CREATE TABLE IF NOT EXISTS verification_logs (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  patient_id      UUID REFERENCES patients(id),
  medicine_id     UUID REFERENCES medicines(id),
  prescription_id UUID REFERENCES prescriptions(id),
  performed_by    UUID REFERENCES users(id),
  status          TEXT NOT NULL CHECK (status IN ('PASS', 'MISMATCH', 'ALERT')),
  risk_level      TEXT NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
  reason          TEXT,
  checks_json     JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at      TIMESTAMPTZ DEFAULT now()
);

-- ADMINISTRATION RECORDS
CREATE TABLE IF NOT EXISTS administration_records (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  prescription_id     UUID REFERENCES prescriptions(id),
  verification_log_id UUID REFERENCES verification_logs(id) ON DELETE CASCADE,
  administered_by     UUID REFERENCES users(id),
  dose_given          TEXT NOT NULL,
  administered_at     TIMESTAMPTZ DEFAULT now(),
  notes               TEXT
);

-- ALERTS
CREATE TABLE IF NOT EXISTS alerts (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  verification_log_id UUID REFERENCES verification_logs(id) ON DELETE CASCADE,
  alert_type          TEXT NOT NULL
                      CHECK (alert_type IN ('WRONG_MEDICINE','DOSE_MISMATCH','EXPIRED_DRUG','INACTIVE_PRESCRIPTION','SCAN_ERROR')),
  risk_level          TEXT NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
  reason              TEXT NOT NULL,
  recommended_action  TEXT,
  resolved            BOOLEAN DEFAULT FALSE,
  resolved_by         UUID REFERENCES users(id),
  resolved_at         TIMESTAMPTZ,
  created_at          TIMESTAMPTZ DEFAULT now()
);

-- ===========================
-- 2. INDEXES
-- ===========================

CREATE INDEX IF NOT EXISTS idx_patients_patient_code ON patients(patient_code);
CREATE INDEX IF NOT EXISTS idx_medicines_medicine_code ON medicines(medicine_code);
CREATE INDEX IF NOT EXISTS idx_prescriptions_patient_id ON prescriptions(patient_id);
CREATE INDEX IF NOT EXISTS idx_prescriptions_status ON prescriptions(status);
CREATE INDEX IF NOT EXISTS idx_verification_logs_created_at ON verification_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_alerts_resolved ON alerts(resolved);

-- ===========================
-- 3. AUTH TRIGGER
-- ===========================

CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.users (id, name, email, role, ward)
  VALUES (
    NEW.id,
    COALESCE(NEW.raw_user_meta_data ->> 'name', 'Unknown'),
    NEW.email,
    COALESCE(NEW.raw_user_meta_data ->> 'role', 'staff'),
    COALESCE(NEW.raw_user_meta_data ->> 'ward', 'Unassigned')
  );
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW
  EXECUTE FUNCTION public.handle_new_user();

-- ===========================
-- 4. ROW LEVEL SECURITY
-- ===========================

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE patients ENABLE ROW LEVEL SECURITY;
ALTER TABLE medicines ENABLE ROW LEVEL SECURITY;
ALTER TABLE prescriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE verification_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE administration_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE alerts ENABLE ROW LEVEL SECURITY;

-- service_role bypasses RLS by default in Supabase.
-- Policies below grant read/write to authenticated users.

-- USERS: read own profile only
CREATE POLICY "users_select_own"
  ON users FOR SELECT
  USING (auth.uid() = id);

-- PATIENTS: authenticated can read all
CREATE POLICY "patients_select_auth"
  ON patients FOR SELECT
  TO authenticated
  USING (true);

-- MEDICINES: authenticated can read all
CREATE POLICY "medicines_select_auth"
  ON medicines FOR SELECT
  TO authenticated
  USING (true);

-- PRESCRIPTIONS: authenticated can read all, insert own
CREATE POLICY "prescriptions_select_auth"
  ON prescriptions FOR SELECT
  TO authenticated
  USING (true);

CREATE POLICY "prescriptions_insert_auth"
  ON prescriptions FOR INSERT
  TO authenticated
  WITH CHECK (true);

-- VERIFICATION_LOGS: authenticated can read all, insert own
CREATE POLICY "vlogs_select_auth"
  ON verification_logs FOR SELECT
  TO authenticated
  USING (true);

CREATE POLICY "vlogs_insert_auth"
  ON verification_logs FOR INSERT
  TO authenticated
  WITH CHECK (true);

-- ADMINISTRATION_RECORDS: authenticated can read/insert
CREATE POLICY "adminrec_select_auth"
  ON administration_records FOR SELECT
  TO authenticated
  USING (true);

CREATE POLICY "adminrec_insert_auth"
  ON administration_records FOR INSERT
  TO authenticated
  WITH CHECK (true);

-- ALERTS: authenticated can read all, update resolved status
CREATE POLICY "alerts_select_auth"
  ON alerts FOR SELECT
  TO authenticated
  USING (true);

CREATE POLICY "alerts_insert_auth"
  ON alerts FOR INSERT
  TO authenticated
  WITH CHECK (true);

CREATE POLICY "alerts_update_auth"
  ON alerts FOR UPDATE
  TO authenticated
  USING (true)
  WITH CHECK (true);

-- ===========================
-- 5. DEMO SEED DATA
-- ===========================
-- Auth users MUST be created first (public.users FK references auth.users)
-- Passwords are bcrypt hashes of 'MediGuard@123'

-- Create auth users (idempotent via DO block)
DO $$
DECLARE
  doctor_id UUID := '00000000-0000-0000-0000-000000000001';
  nurse_id  UUID := '00000000-0000-0000-0000-000000000002';
BEGIN
  -- Dr. Sameer Khan
  IF NOT EXISTS (SELECT 1 FROM auth.users WHERE id = doctor_id) THEN
    INSERT INTO auth.users (
      id, instance_id, aud, role, email, encrypted_password,
      email_confirmed_at, raw_user_meta_data, raw_app_meta_data,
      created_at, updated_at, confirmation_token, recovery_token
    ) VALUES (
      doctor_id, '00000000-0000-0000-0000-000000000000', 'authenticated', 'authenticated',
      'sameer@mediguard.test',
      crypt('MediGuard@123', gen_salt('bf')),
      now(),
      jsonb_build_object('name', 'Dr. Sameer Khan', 'role', 'doctor', 'ward', 'Cardiology'),
      '{"provider": "email", "providers": ["email"]}'::jsonb,
      now(), now(), '', ''
    );
  END IF;

  -- Email identity required for Supabase Auth sign-in
  IF NOT EXISTS (SELECT 1 FROM auth.identities WHERE user_id = doctor_id) THEN
    INSERT INTO auth.identities (
      id, user_id, provider_id, provider, identity_data, last_sign_in_at, created_at, updated_at
    ) VALUES (
      doctor_id, doctor_id, 'sameer@mediguard.test', 'email',
      jsonb_build_object('sub', doctor_id::text, 'email', 'sameer@mediguard.test',
                         'email_verified', true, 'phone_verified', false),
      now(), now(), now()
    );
  END IF;

  -- Nurse Priya Patel
  IF NOT EXISTS (SELECT 1 FROM auth.users WHERE id = nurse_id) THEN
    INSERT INTO auth.users (
      id, instance_id, aud, role, email, encrypted_password,
      email_confirmed_at, raw_user_meta_data, raw_app_meta_data,
      created_at, updated_at, confirmation_token, recovery_token
    ) VALUES (
      nurse_id, '00000000-0000-0000-0000-000000000000', 'authenticated', 'authenticated',
      'priya@mediguard.test',
      crypt('MediGuard@123', gen_salt('bf')),
      now(),
      jsonb_build_object('name', 'Nurse Priya Patel', 'role', 'nurse', 'ward', 'Ward-A'),
      '{"provider": "email", "providers": ["email"]}'::jsonb,
      now(), now(), '', ''
    );
  END IF;

  -- Email identity required for Supabase Auth sign-in
  IF NOT EXISTS (SELECT 1 FROM auth.identities WHERE user_id = nurse_id) THEN
    INSERT INTO auth.identities (
      id, user_id, provider_id, provider, identity_data, last_sign_in_at, created_at, updated_at
    ) VALUES (
      nurse_id, nurse_id, 'priya@mediguard.test', 'email',
      jsonb_build_object('sub', nurse_id::text, 'email', 'priya@mediguard.test',
                         'email_verified', true, 'phone_verified', false),
      now(), now(), now()
    );
  END IF;
END $$;

-- Public users profile (trigger should auto-create, but insert as fallback)
INSERT INTO users (id, name, email, role, ward)
VALUES
  ('00000000-0000-0000-0000-000000000001', 'Dr. Sameer Khan',  'sameer@mediguard.test', 'doctor', 'Cardiology'),
  ('00000000-0000-0000-0000-000000000002', 'Nurse Priya Patel', 'priya@mediguard.test', 'nurse',  'Ward-A')
ON CONFLICT (id) DO NOTHING;

-- Patients
INSERT INTO patients (patient_code, name, dob, gender, ward, bed_no, allergies)
VALUES
  ('P001', 'Aarav Sharma',   '1985-04-12', 'MALE',   'Ward-A', '101', ARRAY['Penicillin']),
  ('P002', 'Kavita Joshi',   '1992-07-23', 'FEMALE', 'Ward-B', '204', ARRAY['Ibuprofen'])
ON CONFLICT (patient_code) DO NOTHING;

-- Medicines
INSERT INTO medicines (medicine_code, name, generic_name, strength, dosage_form, manufacturer, expiry_date, stock_qty)
VALUES
  ('MED-2291', 'Paracetamol 500',  'Paracetamol',     '500mg', 'tablet',  'Cipla',      '2027-12-31', 500),
  ('MED-9002', 'Amoxicillin 250',  'Amoxicillin',     '250mg', 'capsule', 'Sun Pharma', '2027-10-15', 300),
  ('MED-3344', 'Cetirizine 10',    'Cetirizine',      '10mg',  'tablet',  'Zydus',      '2027-12-31', 200),
  ('MED-EXP1', 'Cough Syrup 100',  'Dextromethorphan','100ml', 'syrup',   'Himalaya',   '2024-01-01',  80)
ON CONFLICT (medicine_code) DO NOTHING;

-- Prescriptions
INSERT INTO prescriptions (patient_id, medicine_id, dosage, frequency, route, start_date, end_date, prescribed_by, status)
SELECT
  p.id, m.id, '500mg', 'Twice a day', 'Oral', '2026-01-15', '2026-02-15',
  '00000000-0000-0000-0000-000000000001', 'ACTIVE'
FROM patients p, medicines m
WHERE p.patient_code = 'P001' AND m.medicine_code = 'MED-2291'
ON CONFLICT DO NOTHING;

INSERT INTO prescriptions (patient_id, medicine_id, dosage, frequency, route, start_date, end_date, prescribed_by, status)
SELECT
  p.id, m.id, '10mg', 'Once a day', 'Oral', '2025-12-01', '2025-12-15',
  '00000000-0000-0000-0000-000000000001', 'COMPLETED'
FROM patients p, medicines m
WHERE p.patient_code = 'P002' AND m.medicine_code = 'MED-3344'
ON CONFLICT DO NOTHING;

-- Scenario 4: P002 has an ACTIVE (but expired drug) prescription so expiry alone triggers the alert
INSERT INTO prescriptions (patient_id, medicine_id, dosage, frequency, route, start_date, end_date, prescribed_by, status)
SELECT
  p.id, m.id, '10ml', 'Three times a day', 'Oral', '2026-01-01', '2026-12-31',
  '00000000-0000-0000-0000-000000000001', 'ACTIVE'
FROM patients p, medicines m
WHERE p.patient_code = 'P002' AND m.medicine_code = 'MED-EXP1'
ON CONFLICT DO NOTHING;

-- ===========================
-- 6. DEMO RESET SCRIPT
--    Run this before each judge demo
-- ===========================

-- Uncomment and run to reset:
-- TRUNCATE administration_records, alerts, verification_logs CASCADE;
