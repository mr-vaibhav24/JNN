import { WardsView, type Ward } from "./view";

/** Reads the ward list on the server, so a slow phone shows it at once instead of after its scripts. */
async function wards(): Promise<Ward[] | null> {
  try {
    const answer = await fetch(`${process.env.JNN_API_URL ?? "http://127.0.0.1:8000"}/api/v1/public/wards`, { next: { revalidate: 600 } });
    return answer.ok ? ((await answer.json()) as Ward[]) : null;
  } catch {
    return null; // the phone asks again itself
  }
}

export default async function WardsPage() {
  return <WardsView first={await wards()} />;
}
