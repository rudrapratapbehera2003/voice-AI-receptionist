-- Developer-only: run as PostgreSQL database owner after account exists.
UPDATE users SET role='admin' WHERE email='admin@example.com';
SELECT id,full_name,email,role FROM users WHERE email='admin@example.com';
