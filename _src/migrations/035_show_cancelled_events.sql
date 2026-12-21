-- CHIDAOBA update 035: cancelled camps and seminars stay visible with a "Cancelled" notice, so people who saw
-- the poster or the link know. Requests are still refused for them (register_for_camp only accepts published events).
-- Safe to run more than once.
drop policy if exists camps_public_read on public.camps;
create policy camps_public_read on public.camps for select
  using (status in ('published','sold_out','completed','cancelled') or public.is_admin());
