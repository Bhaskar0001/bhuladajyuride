export type UserRole = 'passenger' | 'driver' | 'coordinator' | 'union' | 'admin';

export type BookingType = 'RIDE_NOW' | 'SCHEDULED' | 'SHARED_SEAT';

export type BookingStatus =
  | 'REQUESTED'
  | 'MATCHING'
  | 'DRIVER_ACCEPTED'
  | 'BOOKED'
  | 'DRIVER_ARRIVING'
  | 'DRIVER_ARRIVED'
  | 'TRIP_STARTED'
  | 'COMPLETED'
  | 'EXPIRED'
  | 'CANCELLED'
  | 'DRIVER_NO_SHOW'
  | 'PASSENGER_NO_SHOW'
  | 'DISPUTED';

export interface PublicConfig {
  shared_seat_enabled: boolean;
  support_phone: string | null;
  policy_version: string | null;
}

export interface ApiErrorBody {
  code: string;
  message: string;
}

export interface HealthResponse {
  status: 'ok' | 'degraded';
  checked_at: string;
}
