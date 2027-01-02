"""M3 scoped versioned reservation policy, allocations and private contacts."""

from alembic import op

revision = "0003_reservations"
down_revision = "0002_configuration"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA public")
    op.create_unique_constraint(
        "uq_dining_table_scope_id", "dining_tables", ["org_id", "branch_id", "id"]
    )
    op.execute("""
CREATE TABLE reservation_throttles (
	bucket VARCHAR(64) NOT NULL,
	"window" INTEGER NOT NULL,
	count INTEGER NOT NULL,
	PRIMARY KEY (bucket)
)
""")
    op.execute("""
CREATE TABLE booking_policies (
	version INTEGER NOT NULL,
	terms JSONB NOT NULL,
	published_at TIMESTAMP WITH TIME ZONE NOT NULL,
	id UUID NOT NULL,
	org_id UUID NOT NULL,
	branch_id UUID NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
	UNIQUE (org_id, branch_id, id),
	UNIQUE (org_id, branch_id, version),
	CONSTRAINT policy_shape CHECK (version > 0 AND jsonb_typeof(terms) = 'object')
)
""")
    op.execute("""
CREATE TABLE reservation_guest_sessions (
	token_hash VARCHAR(64) NOT NULL,
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
	revoked_at TIMESTAMP WITH TIME ZONE,
	id UUID NOT NULL,
	org_id UUID NOT NULL,
	branch_id UUID NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
	UNIQUE (org_id, branch_id, id),
	UNIQUE (token_hash)
)
""")
    op.execute("""
CREATE TABLE reservations (
	policy_id UUID NOT NULL,
	policy_version INTEGER NOT NULL,
	terms JSONB NOT NULL,
	guest_session_id UUID,
	starts_at TIMESTAMP WITH TIME ZONE NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	expires_at TIMESTAMP WITH TIME ZONE,
	terminal_at TIMESTAMP WITH TIME ZONE,
	party_size INTEGER NOT NULL,
	version INTEGER NOT NULL,
	source VARCHAR(8) NOT NULL,
	state VARCHAR(12) NOT NULL,
	reference VARCHAR(32),
	id UUID NOT NULL,
	org_id UUID NOT NULL,
	branch_id UUID NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
	UNIQUE (org_id, branch_id, id),
	FOREIGN KEY(org_id, branch_id, policy_id) REFERENCES booking_policies (org_id, branch_id, id),
	FOREIGN KEY(org_id, branch_id, guest_session_id)
        REFERENCES reservation_guest_sessions (org_id, branch_id, id),
	UNIQUE (org_id, branch_id, reference),
	CONSTRAINT reservation_shape CHECK (party_size BETWEEN 1 AND 6 AND version > 0),
	CONSTRAINT reservation_source CHECK (
        (source='WEB' AND guest_session_id IS NOT NULL AND expires_at IS NOT NULL)
        OR (source='PHONE' AND guest_session_id IS NULL AND expires_at IS NULL)),
	CONSTRAINT reservation_state CHECK (
        state IN ('HOLD','CONFIRMED','EXPIRED','CANCELLED','NO_SHOW')
        AND ((state IN ('EXPIRED','CANCELLED','NO_SHOW')) = (terminal_at IS NOT NULL))
        AND (state NOT IN ('CONFIRMED','NO_SHOW') OR reference IS NOT NULL)
        AND (state NOT IN ('HOLD','EXPIRED') OR reference IS NULL))
)
""")
    op.execute("""
CREATE INDEX ix_reservation_day ON reservations (org_id, branch_id, starts_at, id)
""")
    op.execute("""
CREATE INDEX ix_reservation_due ON reservations (org_id, branch_id, expires_at)
WHERE state = 'HOLD'
""")
    op.execute("""
CREATE INDEX ix_reservation_guest ON reservations (org_id, branch_id, guest_session_id, created_at)
""")
    op.execute("""
CREATE UNIQUE INDEX uq_reservation_guest_hold ON reservations (org_id, branch_id, guest_session_id)
WHERE state = 'HOLD'
""")
    op.execute("""
CREATE TABLE reservation_allocations (
	reservation_id UUID NOT NULL,
	table_id UUID NOT NULL,
	starts_at TIMESTAMP WITH TIME ZONE NOT NULL,
	ends_at TIMESTAMP WITH TIME ZONE NOT NULL,
	released_at TIMESTAMP WITH TIME ZONE,
	id UUID NOT NULL,
	org_id UUID NOT NULL,
	branch_id UUID NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(org_id, branch_id, reservation_id) REFERENCES reservations (org_id, branch_id, id),
	FOREIGN KEY(org_id, branch_id, table_id) REFERENCES dining_tables (org_id, branch_id, id),
	UNIQUE (org_id, branch_id, reservation_id),
	CONSTRAINT reservation_allocation_interval CHECK (starts_at < ends_at),
	CONSTRAINT reservation_allocation_no_overlap EXCLUDE USING gist (
        org_id public.gist_uuid_ops WITH =,
        branch_id public.gist_uuid_ops WITH =,
        table_id public.gist_uuid_ops WITH =,
        tstzrange(starts_at, ends_at, '[)') WITH &&
    ) WHERE (released_at IS NULL)
)
""")
    op.execute("""
CREATE TABLE reservation_audit (
	reservation_id UUID,
	actor VARCHAR(48) NOT NULL,
	action VARCHAR(40) NOT NULL,
	reason VARCHAR(40),
	at TIMESTAMP WITH TIME ZONE NOT NULL,
	id UUID NOT NULL,
	org_id UUID NOT NULL,
	branch_id UUID NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
	FOREIGN KEY(org_id, branch_id, reservation_id) REFERENCES reservations (org_id, branch_id, id)
)
""")
    op.execute("""
CREATE TABLE reservation_contacts (
	reservation_id UUID NOT NULL,
	name VARCHAR(80) NOT NULL,
	phone VARCHAR(24) NOT NULL,
	notes VARCHAR(240) NOT NULL,
	id UUID NOT NULL,
	org_id UUID NOT NULL,
	branch_id UUID NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(org_id, branch_id, reservation_id) REFERENCES reservations (org_id, branch_id, id),
	UNIQUE (org_id, branch_id, reservation_id)
)
""")
    op.execute("""
CREATE TABLE reservation_replays (
	actor VARCHAR(48) NOT NULL,
	action VARCHAR(64) NOT NULL,
	key VARCHAR(128) NOT NULL,
	fingerprint VARCHAR(64) NOT NULL,
	reservation_id UUID NOT NULL,
	id UUID NOT NULL,
	org_id UUID NOT NULL,
	branch_id UUID NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
	FOREIGN KEY(org_id, branch_id, reservation_id) REFERENCES reservations (org_id, branch_id, id),
	UNIQUE (org_id, branch_id, actor, action, key)
)
""")
    op.execute("""
CREATE FUNCTION reject_booking_policy_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Booking policy versions are immutable';
END;
$$
""")
    op.execute("""
CREATE TRIGGER booking_policy_immutable BEFORE UPDATE OR DELETE ON booking_policies
FOR EACH ROW EXECUTE FUNCTION reject_booking_policy_mutation()
""")


def downgrade():
    op.execute("""
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM reservations) OR EXISTS (SELECT 1 FROM booking_policies)
       OR EXISTS (SELECT 1 FROM reservation_guest_sessions)
       OR EXISTS (SELECT 1 FROM reservation_audit) THEN
        RAISE EXCEPTION 'Downgrade would delete reservation history. Use a reviewed forward fix.';
    END IF;
END;
$$
""")
    op.drop_table("reservation_replays")
    op.drop_table("reservation_contacts")
    op.drop_table("reservation_audit")
    op.drop_table("reservation_allocations")
    op.drop_table("reservations")
    op.drop_table("reservation_guest_sessions")
    op.drop_table("booking_policies")
    op.drop_table("reservation_throttles")
    op.execute("DROP FUNCTION reject_booking_policy_mutation()")
    op.drop_constraint("uq_dining_table_scope_id", "dining_tables", type_="unique")
    # btree_gist is shared by generated schemas and remains installed.
