export type Company = { id: string; name: string; timezone: string };
export type Me = { role: "owner" | "professional"; professional_id: string | null };
export type CompanyDetails = Company & { phone: string; address: string };
export type Service = {
  id: string;
  name: string;
  duration_minutes: number;
  price_cents: number;
  active: boolean;
};
export type Professional = { id: string; name: string; active: boolean; service_ids: string[] };
export type Shift = { weekday: number; start_time: string; end_time: string };
export type TimeOff = { id: string; starts_at: string; ends_at: string };
export type AppointmentStatus = "booked" | "done" | "no_show" | "cancelled";
export type Appointment = {
  id: string;
  professional_id: string;
  service_id: string;
  customer_name: string;
  customer_phone: string;
  starts_at: string;
  ends_at: string;
  price_cents: number;
  status: AppointmentStatus;
  deposit: "pending" | "paid" | "expired" | null;
  confirmed: boolean;
};
export type Waiting = {
  customer_name: string;
  customer_phone: string;
  service_id: string;
  professional_id: string | null;
  date_from: string;
  date_to: string;
};
export type PublicSalon = {
  name: string;
  address: string;
  phone: string;
  timezone: string;
  services: {
    id: string;
    name: string;
    duration_minutes: number;
    price_cents: number;
    professionals: { id: string; name: string }[];
  }[];
};
export type Deposit = { id: string; amount_cents: number; qr_code: string; expires_at: string };
export type Booked = {
  starts_at: string;
  service: string;
  professional: string;
  deposit: Deposit | null;
};
export type Summary = {
  booked: number;
  done: number;
  no_show: number;
  cancelled: number;
  done_cents: number;
  booked_cents: number;
  occupancy: number | null;
  filled: number;
  recovered_cents: number;
};
export type Recovered = { filled: number; recovered_cents: number };
