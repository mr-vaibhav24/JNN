/** Same numbers as the server's `clean_mobile`: Indian mobiles, with or without +91, 91, 0, spaces or dashes. */
const gap = String.raw`[\s\-]*`;
export const MOBILE = String.raw`${gap}(?:\+?${gap}9${gap}1${gap}|0${gap})?[6-9](?:${gap}[0-9]){9}${gap}`;

/** Opens the phone's own map app. iPhones do not understand `geo:` links. */
export function mapLink(lat: number, lon: number, device: string): string {
  return /iPhone|iPad|iPod/.test(device) ? `maps://?daddr=${lat},${lon}` : `geo:${lat},${lon}?q=${lat},${lon}`;
}
