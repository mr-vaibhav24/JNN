import { getMessages } from "@/lib/messages";

export default function Home() {
  const en = getMessages("en");
  const hi = getMessages("hi");
  return (
    <main className="mx-auto max-w-xl px-6 py-24">
      <h1 className="text-3xl font-semibold text-[var(--brand-jaipur)]">{en.title}</h1>
      <p className="mt-4 text-lg">{en.notice}</p>
      <p className="mt-2 text-lg" lang="hi">{hi.notice}</p>
    </main>
  );
}
