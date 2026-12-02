import { WardView } from "./view";

export default async function WardPage({ params }: { params: Promise<{ no: string }> }) {
  const number = (await params).no;
  return <WardView key={number} number={number} />;
}
