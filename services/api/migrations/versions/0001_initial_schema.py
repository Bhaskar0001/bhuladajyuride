"""Initial BHULADAJYU RIDE schema with PostGIS and concurrency safety locks.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-24
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UPGRADE_SQL = """
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE places (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name_en TEXT NOT NULL,
    name_hi TEXT NOT NULL,
    cluster_name TEXT,
    type TEXT NOT NULL CHECK (
        type IN ('village','town','stand','hospital','station','junction','landmark')
    ),
    point geography(POINT, 4326) NOT NULL,
    district TEXT NOT NULL,
    landmark_hint TEXT,
    verified_on_ground BOOLEAN NOT NULL DEFAULT false,
    active BOOLEAN NOT NULL DEFAULT true,
    created_by UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_places_point ON places USING GIST (point);
CREATE INDEX idx_places_search_en ON places (lower(name_en));
CREATE INDEX idx_places_search_hi ON places (name_hi);

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    firebase_uid TEXT UNIQUE,
    phone_e164 TEXT UNIQUE NOT NULL,
    name TEXT,
    language TEXT NOT NULL DEFAULT 'hi' CHECK (language IN ('hi', 'en')),
    home_place_id UUID REFERENCES places(id),
    status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE','SUSPENDED','DELETED')),
    totp_secret_encrypted TEXT,
    totp_enabled BOOLEAN NOT NULL DEFAULT false,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE places
    ADD CONSTRAINT fk_places_created_by FOREIGN KEY (created_by) REFERENCES users(id);

CREATE TABLE unions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT UNIQUE NOT NULL,
    base_place_id UUID REFERENCES places(id),
    contact_phone_e164 TEXT,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','ACTIVE','SUSPENDED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE user_roles (
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('passenger','driver','coordinator','union','admin')),
    union_id UUID REFERENCES unions(id),
    granted_by UUID REFERENCES users(id),
    granted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, role)
);

CREATE TABLE emergency_contacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    phone_e164 TEXT NOT NULL,
    relationship TEXT,
    is_primary BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE family_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    phone_e164 TEXT NOT NULL,
    relationship TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE saved_places (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    label TEXT NOT NULL,
    place_id UUID REFERENCES places(id),
    point geography(POINT, 4326),
    landmark TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE consents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    policy_version TEXT NOT NULL,
    consent_type TEXT NOT NULL CHECK (
        consent_type IN ('terms','privacy','location','caller_booking')
    ),
    recorded_by UUID REFERENCES users(id),
    accepted_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE user_devices (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expo_push_token TEXT UNIQUE NOT NULL,
    platform TEXT NOT NULL CHECK (platform IN ('android','web')),
    last_active_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE routes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT UNIQUE NOT NULL,
    origin_place_id UUID NOT NULL REFERENCES places(id),
    destination_place_id UUID NOT NULL REFERENCES places(id),
    road_note_en TEXT,
    road_note_hi TEXT,
    approx_distance_km NUMERIC(6,2),
    active BOOLEAN NOT NULL DEFAULT true,
    verified_on_ground BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE route_stops (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    route_id UUID NOT NULL REFERENCES routes(id) ON DELETE CASCADE,
    place_id UUID NOT NULL REFERENCES places(id),
    stop_order INT NOT NULL,
    road_note TEXT,
    UNIQUE (route_id, stop_order),
    UNIQUE (route_id, place_id)
);

CREATE TABLE vehicle_categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code TEXT UNIQUE NOT NULL,
    name_en TEXT NOT NULL,
    name_hi TEXT NOT NULL,
    max_passengers INT NOT NULL CHECK (max_passengers >= 1),
    active BOOLEAN NOT NULL DEFAULT true,
    sort_order INT NOT NULL DEFAULT 0
);

CREATE TABLE fare_bands (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    route_id UUID NOT NULL REFERENCES routes(id),
    vehicle_category_id UUID NOT NULL REFERENCES vehicle_categories(id),
    min_fare_paise BIGINT NOT NULL CHECK (min_fare_paise >= 0),
    max_fare_paise BIGINT NOT NULL CHECK (max_fare_paise >= min_fare_paise),
    updated_by UUID REFERENCES users(id),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (route_id, vehicle_category_id)
);

CREATE TABLE drivers (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    union_id UUID REFERENCES unions(id),
    base_place_id UUID REFERENCES places(id),
    service_radius_km NUMERIC(5,2) NOT NULL DEFAULT 15,
    online BOOLEAN NOT NULL DEFAULT false,
    verification_status TEXT NOT NULL DEFAULT 'PENDING' CHECK (
        verification_status IN ('DRAFT','PENDING','VERIFIED','REJECTED','EXPIRED','SUSPENDED')
    ),
    last_seen_at TIMESTAMPTZ,
    last_point geography(POINT, 4326),
    last_location_at TIMESTAMPTZ,
    photo_file_key TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_drivers_geo_online
    ON drivers USING GIST (last_point)
    WHERE online = true AND verification_status = 'VERIFIED';

CREATE TABLE driver_routes (
    driver_id UUID NOT NULL REFERENCES drivers(user_id) ON DELETE CASCADE,
    route_id UUID NOT NULL REFERENCES routes(id) ON DELETE CASCADE,
    PRIMARY KEY (driver_id, route_id)
);

CREATE TABLE vehicles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    driver_id UUID NOT NULL REFERENCES drivers(user_id) ON DELETE CASCADE,
    registration_number TEXT UNIQUE NOT NULL,
    category_id UUID NOT NULL REFERENCES vehicle_categories(id),
    seats INT NOT NULL CHECK (seats >= 1 AND seats <= 30),
    permit_type TEXT NOT NULL,
    active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_type TEXT NOT NULL CHECK (owner_type IN ('driver','vehicle')),
    owner_id UUID NOT NULL,
    doc_type TEXT NOT NULL CHECK (
        doc_type IN ('licence','rc','insurance','fitness','permit','id_proof')
    ),
    file_key TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    size_bytes INT NOT NULL CHECK (size_bytes > 0),
    doc_number TEXT,
    expires_on DATE,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (
        status IN ('PENDING','APPROVED','REJECTED','EXPIRED')
    ),
    reviewed_by UUID REFERENCES users(id),
    reviewed_at TIMESTAMPTZ,
    rejection_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_documents_owner ON documents (owner_type, owner_id, doc_type);
CREATE INDEX idx_documents_expiry ON documents (expires_on) WHERE status = 'APPROVED';

CREATE TABLE bookings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_code TEXT UNIQUE NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('RIDE_NOW','SCHEDULED','SHARED_SEAT')),
    passenger_id UUID NOT NULL REFERENCES users(id),
    booked_by UUID NOT NULL REFERENCES users(id),
    traveller_name TEXT,
    traveller_phone_e164 TEXT,
    linked_booking_id UUID REFERENCES bookings(id),
    pickup_place_id UUID REFERENCES places(id),
    pickup_point geography(POINT, 4326) NOT NULL,
    pickup_label TEXT NOT NULL,
    pickup_landmark TEXT,
    drop_place_id UUID REFERENCES places(id),
    drop_point geography(POINT, 4326) NOT NULL,
    drop_label TEXT NOT NULL,
    route_id UUID REFERENCES routes(id),
    vehicle_category_id UUID REFERENCES vehicle_categories(id),
    requested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    scheduled_start TIMESTAMPTZ NOT NULL,
    scheduled_end TIMESTAMPTZ NOT NULL,
    window_label TEXT,
    passengers_count INT NOT NULL CHECK (passengers_count >= 1),
    luggage TEXT NOT NULL DEFAULT 'NONE' CHECK (luggage IN ('NONE','SMALL','LARGE')),
    driver_id UUID REFERENCES drivers(user_id),
    vehicle_id UUID REFERENCES vehicles(id),
    fare_paise BIGINT CHECK (fare_paise >= 0),
    status TEXT NOT NULL CHECK (status IN (
        'REQUESTED','MATCHING','DRIVER_ACCEPTED','BOOKED',
        'DRIVER_ARRIVING','DRIVER_ARRIVED','TRIP_STARTED','COMPLETED',
        'EXPIRED','CANCELLED','DRIVER_NO_SHOW','PASSENGER_NO_SHOW','DISPUTED'
    )),
    pickup_otp_hash TEXT,
    pickup_otp_ciphertext TEXT,
    pickup_otp_attempts INT NOT NULL DEFAULT 0,
    pickup_otp_locked_until TIMESTAMPTZ,
    cancelled_by UUID REFERENCES users(id),
    cancellation_reason TEXT,
    search_expires_at TIMESTAMPTZ,
    driver_reconfirmed_at TIMESTAMPTZ,
    version INT NOT NULL DEFAULT 1,
    idempotency_key TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_booking_idempotency UNIQUE (booked_by, idempotency_key),
    CONSTRAINT chk_booking_window CHECK (scheduled_end > scheduled_start)
);

-- Safety lock: one active booking per DRIVER for any overlapping time range
ALTER TABLE bookings ADD CONSTRAINT excl_driver_active_window
    EXCLUDE USING gist (
        driver_id WITH =,
        tstzrange(scheduled_start, scheduled_end, '[)') WITH &&
    )
    WHERE (
        driver_id IS NOT NULL
        AND type IN ('RIDE_NOW','SCHEDULED')
        AND status IN ('DRIVER_ACCEPTED','BOOKED','DRIVER_ARRIVING','DRIVER_ARRIVED','TRIP_STARTED')
    );

-- Safety lock: one active booking per VEHICLE for any overlapping time range
ALTER TABLE bookings ADD CONSTRAINT excl_vehicle_active_window
    EXCLUDE USING gist (
        vehicle_id WITH =,
        tstzrange(scheduled_start, scheduled_end, '[)') WITH &&
    )
    WHERE (
        vehicle_id IS NOT NULL
        AND type IN ('RIDE_NOW','SCHEDULED')
        AND status IN ('DRIVER_ACCEPTED','BOOKED','DRIVER_ARRIVING','DRIVER_ARRIVED','TRIP_STARTED')
    );

CREATE TABLE ride_offers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id UUID NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    driver_id UUID NOT NULL REFERENCES drivers(user_id),
    vehicle_id UUID REFERENCES vehicles(id),
    batch_number INT NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (
        status IN ('PENDING','ACCEPTED','REJECTED','EXPIRED','SUPERSEDED')
    ),
    quoted_fare_paise BIGINT CHECK (quoted_fare_paise >= 0),
    expires_at TIMESTAMPTZ NOT NULL,
    responded_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (booking_id, driver_id)
);

CREATE TABLE trips (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    driver_id UUID NOT NULL REFERENCES drivers(user_id),
    vehicle_id UUID NOT NULL REFERENCES vehicles(id),
    route_id UUID NOT NULL REFERENCES routes(id),
    trip_type TEXT NOT NULL CHECK (trip_type IN ('SCHEDULED_PRIVATE','SHARED_SEAT')),
    departs_at TIMESTAMPTZ NOT NULL,
    estimated_ends_at TIMESTAMPTZ NOT NULL,
    cutoff_at TIMESTAMPTZ NOT NULL,
    seats_total INT NOT NULL CHECK (seats_total >= 1),
    seats_taken INT NOT NULL DEFAULT 0 CHECK (seats_taken >= 0),
    seat_fare_paise BIGINT NOT NULL CHECK (seat_fare_paise >= 0),
    status TEXT NOT NULL DEFAULT 'PUBLISHED' CHECK (
        status IN ('PUBLISHED','FULL','STARTED','COMPLETED','CANCELLED')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_trip_seats CHECK (seats_taken <= seats_total)
);

CREATE TABLE seat_bookings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id UUID NOT NULL REFERENCES trips(id),
    booking_id UUID UNIQUE NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    seats INT NOT NULL CHECK (seats >= 1),
    boarding_stop_id UUID REFERENCES route_stops(id),
    passenger_details JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE booking_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id UUID NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    from_status TEXT,
    to_status TEXT NOT NULL,
    actor_user_id UUID REFERENCES users(id),
    actor_role TEXT,
    reason TEXT,
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE trip_shares (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id UUID NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    token_hash TEXT UNIQUE NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE driver_location_pings (
    id BIGSERIAL PRIMARY KEY,
    booking_id UUID NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    driver_id UUID NOT NULL REFERENCES drivers(user_id),
    point geography(POINT, 4326) NOT NULL,
    accuracy_m NUMERIC(6,2),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id UUID UNIQUE NOT NULL REFERENCES bookings(id),
    method TEXT NOT NULL CHECK (method IN ('CASH','UPI_DIRECT')),
    amount_paise BIGINT NOT NULL CHECK (amount_paise >= 0),
    received_confirmed_by UUID REFERENCES drivers(user_id),
    received_confirmed_at TIMESTAMPTZ,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE ratings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id UUID NOT NULL REFERENCES bookings(id),
    rater_id UUID NOT NULL REFERENCES users(id),
    ratee_id UUID NOT NULL REFERENCES users(id),
    stars INT NOT NULL CHECK (stars BETWEEN 1 AND 5),
    tags TEXT[],
    comment TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (booking_id, rater_id)
);

CREATE TABLE complaints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id UUID REFERENCES bookings(id),
    reporter_id UUID NOT NULL REFERENCES users(id),
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','IN_REVIEW','CLOSED')),
    resolution_note TEXT,
    resolved_by UUID REFERENCES users(id),
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE incidents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id UUID REFERENCES bookings(id),
    reporter_id UUID NOT NULL REFERENCES users(id),
    severity TEXT NOT NULL CHECK (severity IN ('SOS','HIGH','MEDIUM','LOW')),
    point geography(POINT, 4326),
    description TEXT,
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (
        status IN ('OPEN','ACKNOWLEDGED','ESCALATED_112','RESOLVED')
    ),
    handled_by UUID REFERENCES users(id),
    resolution_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    title_en TEXT NOT NULL,
    title_hi TEXT NOT NULL,
    body_en TEXT NOT NULL,
    body_hi TEXT NOT NULL,
    data JSONB,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE idempotency_keys (
    user_id UUID NOT NULL REFERENCES users(id),
    idempotency_key TEXT NOT NULL,
    method TEXT NOT NULL,
    path TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    status_code INT NOT NULL,
    response_body JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, idempotency_key)
);

CREATE TABLE jobs (
    id BIGSERIAL PRIMARY KEY,
    job_type TEXT NOT NULL,
    payload JSONB NOT NULL,
    run_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    attempts INT NOT NULL DEFAULT 0,
    max_attempts INT NOT NULL DEFAULT 5,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (
        status IN ('PENDING','RUNNING','DONE','FAILED')
    ),
    last_error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_jobs_poll ON jobs (run_at) WHERE status = 'PENDING';

CREATE TABLE app_settings (
    key TEXT PRIMARY KEY,
    value JSONB NOT NULL,
    updated_by UUID REFERENCES users(id),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE audit_logs (
    id BIGSERIAL PRIMARY KEY,
    actor_user_id UUID REFERENCES users(id),
    actor_role TEXT,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    before_state JSONB,
    after_state JSONB,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""

DOWNGRADE_SQL = """
DROP TABLE IF EXISTS audit_logs;
DROP TABLE IF EXISTS app_settings;
DROP TABLE IF EXISTS jobs;
DROP TABLE IF EXISTS idempotency_keys;
DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS incidents;
DROP TABLE IF EXISTS complaints;
DROP TABLE IF EXISTS ratings;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS driver_location_pings;
DROP TABLE IF EXISTS trip_shares;
DROP TABLE IF EXISTS booking_events;
DROP TABLE IF EXISTS seat_bookings;
DROP TABLE IF EXISTS trips;
DROP TABLE IF EXISTS ride_offers;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS documents;
DROP TABLE IF EXISTS vehicles;
DROP TABLE IF EXISTS driver_routes;
DROP TABLE IF EXISTS drivers;
DROP TABLE IF EXISTS fare_bands;
DROP TABLE IF EXISTS vehicle_categories;
DROP TABLE IF EXISTS route_stops;
DROP TABLE IF EXISTS routes;
DROP TABLE IF EXISTS user_devices;
DROP TABLE IF EXISTS consents;
DROP TABLE IF EXISTS saved_places;
DROP TABLE IF EXISTS family_members;
DROP TABLE IF EXISTS emergency_contacts;
DROP TABLE IF EXISTS user_roles;
DROP TABLE IF EXISTS unions;
ALTER TABLE IF EXISTS places DROP CONSTRAINT IF EXISTS fk_places_created_by;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS places;
"""


def upgrade() -> None:
    op.execute(UPGRADE_SQL)


def downgrade() -> None:
    op.execute(DOWNGRADE_SQL)
