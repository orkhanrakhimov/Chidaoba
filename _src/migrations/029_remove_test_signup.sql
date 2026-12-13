-- 029: remove the address used to test the robot check on 13 Dec 2026. Safe to run twice.
delete from public.subscribers where email in ('robot-test@example.com', 'robot-test-2@example.com');
