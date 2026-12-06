-- The switch for trying a new hearing model on real calls (JNN-056). Off until a developer
-- admin turns it on; Neha then lets the trial model hear 5 of 100 calls and compares the rest.
\set ON_ERROR_STOP on
SET search_path = jnn, public;

INSERT INTO switches(name, is_on) VALUES ('hearing_trial', false) ON CONFLICT (name) DO NOTHING;
