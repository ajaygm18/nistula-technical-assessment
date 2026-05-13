
CREATE EXTENSION IF NOT EXISTS pgcrypto;
-- Using UUIDs instead of Integer IDs for production quality.

-- Create & Update timestamps for all tables for easy tracking.

-- Same guest id used across all channels as specified in the requirement.
CREATE TABLE guests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name TEXT NOT NULL,
    primary_phone TEXT,
    primary_email TEXT,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Separate table for guest channel where I am storing from multiple sources all within same table
CREATE TABLE guest_channel_identities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    guest_id UUID NOT NULL REFERENCES guests(id) ON DELETE CASCADE,
    source TEXT NOT NULL,
    external_channel_user_id TEXT NOT NULL,
    display_name TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_guest_channel_source CHECK (
        source IN ('whatsapp', 'booking_com', 'airbnb', 'instagram', 'direct')
    ),
    CONSTRAINT uq_guest_channel_identity UNIQUE (source, external_channel_user_id)
);

-- created a separate properties table to be referenced for reservations.
-- This helps to track property specific bookings.
CREATE TABLE properties (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    property_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    max_guests INTEGER NOT NULL CHECK (max_guests > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Stores the reservation records and is linked to guests and properties.
-- Strict range for check in and out dates and status of the reservation.
CREATE TABLE reservations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    reservation_code TEXT NOT NULL UNIQUE,
    guest_id UUID NOT NULL REFERENCES guests(id),
    property_id UUID NOT NULL REFERENCES properties(id),
    check_in_date DATE NOT NULL,
    check_out_date DATE NOT NULL,
    guest_count INTEGER NOT NULL CHECK (guest_count > 0),
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_reservation_dates CHECK (check_out_date > check_in_date),
    CONSTRAINT chk_reservation_status CHECK (
        status IN ('pending', 'confirmed', 'cancelled', 'completed')
    )
);

-- the messages get grouped by conversations and separated by their source
-- so we have clear data of messages separated by source and grouped by conversations.
-- reservation is optional because we get pre sales messages that dont have reservation_id.
-- conversation status for tracking the progress of conversation.
-- strict set of sources and status.
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    guest_id UUID NOT NULL REFERENCES guests(id),
    reservation_id UUID REFERENCES reservations(id),
    source TEXT NOT NULL,
    subject TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    opened_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    closed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_conversation_source CHECK (
        source IN ('whatsapp', 'booking_com', 'airbnb', 'instagram', 'direct')
    ),
    CONSTRAINT chk_conversation_status CHECK (status IN ('open', 'pending_guest', 'pending_team', 'closed'))
);

-- One table that stores all messages across all sources & directions both.
-- It also has column for message status to know if the message is ai_drafted, agent_edited, auto_sent, agent_sent, escalated or failed.
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    guest_id UUID NOT NULL REFERENCES guests(id),
    reservation_id UUID REFERENCES reservations(id),
    source TEXT NOT NULL,
    direction TEXT NOT NULL,
    external_message_id TEXT,
    message_text TEXT NOT NULL,
    message_status TEXT NOT NULL DEFAULT 'received',
    received_at TIMESTAMPTZ,
    sent_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_message_source CHECK (
        source IN ('whatsapp', 'booking_com', 'airbnb', 'instagram', 'direct')
    ),
    CONSTRAINT chk_message_direction CHECK (direction IN ('inbound', 'outbound')),
    CONSTRAINT chk_message_status CHECK (
        message_status IN ('received', 'ai_drafted', 'agent_edited', 'auto_sent', 'agent_sent', 'escalated', 'failed')
    )
);

-- Created an entirely new table for AI messages because these contain columns that will be null for human messages.
-- This is necessary design to keep the main message table clean while also getting all necessary AI metadata.
CREATE TABLE message_ai_metadata (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    inbound_message_id UUID NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    draft_message_id UUID REFERENCES messages(id) ON DELETE SET NULL,
    query_type TEXT NOT NULL,
    confidence_score NUMERIC(4, 2) NOT NULL,
    action TEXT NOT NULL,
    model_name TEXT NOT NULL,
    prompt_version TEXT NOT NULL DEFAULT 'v1',
    failure_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_ai_metadata_query_type CHECK (
        query_type IN (
            'pre_sales_availability',
            'pre_sales_pricing',
            'post_sales_checkin',
            'special_request',
            'complaint',
            'general_enquiry',
            'out_of_scope'
        )
    ),
    CONSTRAINT chk_ai_metadata_confidence CHECK (confidence_score >= 0 AND confidence_score <= 1),
    CONSTRAINT chk_ai_metadata_action CHECK (action IN ('auto_send', 'agent_review', 'escalate'))
);

-- event logs in json format to track all actions taken, it may come in handy for debugging and tracking.
CREATE TABLE message_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    actor_type TEXT NOT NULL,
    actor_id TEXT,
    action TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_message_event_actor CHECK (actor_type IN ('system', 'ai', 'agent')),
    CONSTRAINT chk_message_event_action CHECK (
        action IN ('received', 'ai_drafted', 'agent_edited', 'auto_sent', 'agent_sent', 'escalated', 'sla_escalated')
    )
);


-- Indexing every possible column that will be used in filtering so operations are faster.
-- It is done on foreign keys and important fields.
CREATE INDEX idx_guest_channel_identities_guest_id ON guest_channel_identities(guest_id);
CREATE INDEX idx_reservations_guest_id ON reservations(guest_id);
CREATE INDEX idx_reservations_property_id ON reservations(property_id);
CREATE INDEX idx_conversations_guest_id ON conversations(guest_id);
CREATE INDEX idx_conversations_reservation_id ON conversations(reservation_id);
CREATE INDEX idx_messages_guest_id ON messages(guest_id);
CREATE INDEX idx_messages_reservation_id ON messages(reservation_id);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_source ON messages(source);
CREATE INDEX idx_messages_created_at ON messages(created_at);
CREATE INDEX idx_ai_metadata_query_type ON message_ai_metadata(query_type);
CREATE INDEX idx_ai_metadata_confidence_score ON message_ai_metadata(confidence_score);
CREATE INDEX idx_message_events_message_id ON message_events(message_id);
CREATE INDEX idx_message_events_created_at ON message_events(created_at);


--Design decisions:
-- Instead of putting source as a column in messages I made a new table that stores source & external ID for all guest that links to guest as a foreign key.
-- I made a universal message table for all messages and also a separate table for AI messages metadata ones.
-- added a jsonb column to store event logs directly in postgres for debugging.

--Hardest design decision and why:
-- Instead of having so many null ai meta data fields in the main message table
-- I created a new table for AI metadata that can store AI message specific data and link to the main message table using a foreign key.
