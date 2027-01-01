BEGIN;

-- Running upgrade 0001_foundation -> 0002_configuration

ALTER TABLE memberships DROP CONSTRAINT membership_role;

ALTER TABLE memberships ADD CONSTRAINT membership_role CHECK (role IN ('owner', 'manager', 'kitchen'));

CREATE TABLE branch_profiles (
    introduction VARCHAR(1000) NOT NULL,
    cuisine VARCHAR(100) NOT NULL,
    address VARCHAR(1000) NOT NULL,
    phone VARCHAR(32) NOT NULL,
    id UUID NOT NULL,
    org_id UUID NOT NULL,
    branch_id UUID NOT NULL,
    version INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT profile_version_positive CHECK (version > 0),
    FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
    UNIQUE (org_id, branch_id)
);

CREATE INDEX ix_branch_profiles_branch_id ON branch_profiles (branch_id);

CREATE INDEX ix_branch_profiles_org_id ON branch_profiles (org_id);

CREATE TABLE configuration_audit (
    id UUID NOT NULL,
    org_id UUID NOT NULL,
    branch_id UUID NOT NULL,
    actor_id UUID NOT NULL,
    action VARCHAR(160) NOT NULL,
    object_id UUID NOT NULL,
    before JSONB,
    after JSONB NOT NULL,
    correlation_id VARCHAR(36) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(actor_id) REFERENCES users (id),
    FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id)
);

CREATE INDEX ix_configuration_audit_branch_id ON configuration_audit (branch_id);

CREATE INDEX ix_configuration_audit_org_id ON configuration_audit (org_id);

CREATE TABLE configuration_replays (
    id UUID NOT NULL,
    org_id UUID NOT NULL,
    branch_id UUID NOT NULL,
    actor_id UUID NOT NULL,
    action VARCHAR(160) NOT NULL,
    key VARCHAR(128) NOT NULL,
    request_hash VARCHAR(64) NOT NULL,
    result JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(actor_id) REFERENCES users (id),
    FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
    UNIQUE (org_id, branch_id, actor_id, action, key)
);

CREATE TABLE dining_areas (
    name VARCHAR(100) NOT NULL,
    normalized_name VARCHAR(100) NOT NULL,
    sort_order INTEGER NOT NULL,
    active BOOLEAN NOT NULL,
    id UUID NOT NULL,
    org_id UUID NOT NULL,
    branch_id UUID NOT NULL,
    version INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT area_name_nonempty CHECK (length(trim(name)) > 0),
    CONSTRAINT area_name_normalized CHECK (normalized_name = lower(trim(name))),
    CONSTRAINT area_sort_valid CHECK (sort_order BETWEEN 0 AND 10000),
    CONSTRAINT area_version_positive CHECK (version > 0),
    FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
    UNIQUE (org_id, branch_id, id),
    UNIQUE (org_id, branch_id, normalized_name)
);

CREATE INDEX ix_dining_areas_branch_id ON dining_areas (branch_id);

CREATE INDEX ix_dining_areas_org_id ON dining_areas (org_id);

CREATE TABLE menu_categories (
    name VARCHAR(100) NOT NULL,
    normalized_name VARCHAR(100) NOT NULL,
    sort_order INTEGER NOT NULL,
    archived BOOLEAN NOT NULL,
    id UUID NOT NULL,
    org_id UUID NOT NULL,
    branch_id UUID NOT NULL,
    version INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT category_name_nonempty CHECK (length(trim(name)) > 0),
    CONSTRAINT category_name_normalized CHECK (normalized_name = lower(trim(name))),
    CONSTRAINT category_sort_valid CHECK (sort_order BETWEEN 0 AND 10000),
    CONSTRAINT category_version_positive CHECK (version > 0),
    FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
    UNIQUE (org_id, branch_id, id),
    UNIQUE (org_id, branch_id, normalized_name)
);

CREATE INDEX ix_menu_categories_branch_id ON menu_categories (branch_id);

CREATE INDEX ix_menu_categories_org_id ON menu_categories (org_id);

CREATE TABLE service_date_exceptions (
    local_date DATE NOT NULL,
    closed BOOLEAN NOT NULL,
    active BOOLEAN NOT NULL,
    intervals JSONB NOT NULL,
    id UUID NOT NULL,
    org_id UUID NOT NULL,
    branch_id UUID NOT NULL,
    version INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT closed_has_no_intervals CHECK (NOT closed OR intervals = '[]'::jsonb),
    CONSTRAINT exception_intervals_array CHECK (jsonb_typeof(intervals) = 'array'),
    CONSTRAINT exception_version_positive CHECK (version > 0),
    FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
    UNIQUE (org_id, branch_id, local_date)
);

CREATE INDEX ix_service_date_exceptions_branch_id ON service_date_exceptions (branch_id);

CREATE INDEX ix_service_date_exceptions_org_id ON service_date_exceptions (org_id);

CREATE TABLE service_schedules (
    weekly JSONB NOT NULL,
    id UUID NOT NULL,
    org_id UUID NOT NULL,
    branch_id UUID NOT NULL,
    version INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT weekly_array CHECK (jsonb_typeof(weekly) = 'array'),
    CONSTRAINT schedule_version_positive CHECK (version > 0),
    FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
    UNIQUE (org_id, branch_id)
);

CREATE INDEX ix_service_schedules_branch_id ON service_schedules (branch_id);

CREATE INDEX ix_service_schedules_org_id ON service_schedules (org_id);

CREATE TABLE dining_tables (
    area_id UUID NOT NULL,
    label VARCHAR(40) NOT NULL,
    normalized_label VARCHAR(40) NOT NULL,
    capacity INTEGER NOT NULL,
    active BOOLEAN NOT NULL,
    id UUID NOT NULL,
    org_id UUID NOT NULL,
    branch_id UUID NOT NULL,
    version INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT table_capacity_valid CHECK (capacity BETWEEN 1 AND 20),
    CONSTRAINT table_label_nonempty CHECK (length(trim(label)) > 0),
    CONSTRAINT table_label_normalized CHECK (normalized_label = lower(trim(label))),
    CONSTRAINT table_version_positive CHECK (version > 0),
    FOREIGN KEY(org_id, branch_id, area_id) REFERENCES dining_areas (org_id, branch_id, id),
    FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
    UNIQUE (org_id, branch_id, normalized_label)
);

CREATE INDEX ix_dining_tables_area_id ON dining_tables (area_id);

CREATE INDEX ix_dining_tables_branch_id ON dining_tables (branch_id);

CREATE INDEX ix_dining_tables_org_id ON dining_tables (org_id);

CREATE TABLE menu_items (
    category_id UUID NOT NULL,
    name VARCHAR(100) NOT NULL,
    normalized_name VARCHAR(100) NOT NULL,
    description VARCHAR(1000) NOT NULL,
    price_paise BIGINT NOT NULL,
    currency VARCHAR(3) NOT NULL,
    dietary_tags JSONB NOT NULL,
    image_asset VARCHAR(40),
    sort_order INTEGER NOT NULL,
    available BOOLEAN NOT NULL,
    archived BOOLEAN NOT NULL,
    id UUID NOT NULL,
    org_id UUID NOT NULL,
    branch_id UUID NOT NULL,
    version INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT item_currency_inr CHECK (currency = 'INR'),
    CONSTRAINT item_local_asset_allowlist CHECK (image_asset IS NULL OR image_asset IN ('pizza.jpg','noodles.jpg','brownie.jpg')),
    CONSTRAINT dietary_tags_array CHECK (jsonb_typeof(dietary_tags) = 'array'),
    CONSTRAINT item_name_nonempty CHECK (length(trim(name)) > 0),
    CONSTRAINT item_name_normalized CHECK (normalized_name = lower(trim(name))),
    CONSTRAINT item_price_valid CHECK (price_paise BETWEEN 1 AND 10000000),
    CONSTRAINT item_sort_valid CHECK (sort_order BETWEEN 0 AND 10000),
    CONSTRAINT item_version_positive CHECK (version > 0),
    FOREIGN KEY(org_id, branch_id, category_id) REFERENCES menu_categories (org_id, branch_id, id),
    FOREIGN KEY(org_id, branch_id) REFERENCES branches (org_id, id),
    UNIQUE (org_id, branch_id, category_id, normalized_name)
);

CREATE INDEX ix_menu_items_branch_id ON menu_items (branch_id);

CREATE INDEX ix_menu_items_category_id ON menu_items (category_id);

CREATE INDEX ix_menu_items_org_id ON menu_items (org_id);

UPDATE alembic_version SET version_num='0002_configuration' WHERE alembic_version.version_num = '0001_foundation';

COMMIT;
