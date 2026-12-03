import type { ReactNode } from "react";
import { SampleTable } from "../dashboard/sample-table";
import { Overlay } from "@/components/polaris/overlay";
import { Logo } from "@/components/logo";
import { Palace } from "@/components/palace";
import { ArchIcon, Badge, Button, Card, Check, control, Empty, Field, FilePick, Fold, Kpi, Loading, PageHead, Progress, Stars, Timeline, type Tone } from "@/components/polaris/ui";
import { Choices, Questions } from "./samples";

const colours = ["canvas", "card", "subdued", "wall", "sidebar", "line", "line-strong", "ink", "ink-2", "brand", "brand-2", "brand-jaipur", "gold"];
const tones: [Tone, string][] = [
  ["todo", "To do"], ["progress", "In progress"], ["approval", "Waiting for citizen"],
  ["closed", "Closed"], ["delayed", "Delayed"], ["neutral", "Auto-closed"],
];
const parts = [
  ["colours", "Colours"], ["type", "Text"], ["city", "Pink City"], ["buttons", "Buttons"], ["badges", "Status badges"], ["forms", "Forms"],
  ["choices", "Choices and steps"], ["cards", "Cards and progress"], ["time", "Timeline, questions, empty and loading"], ["table", "Table and message"],
  ["overlays", "Pop-ups"], ["rules", "Rules"],
];

function Part({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section id={id} className="scroll-mt-6 space-y-4">
      <h2 className="font-display text-2xl text-brand">{title}</h2>
      {children}
    </section>
  );
}

export default function StyleGuide() {
  return (
    <div className="space-y-10">
      <header className="space-y-4">
        <PageHead title="Style guide" help="Use these parts on every page. Add a new part here before you use it." />
        <nav aria-label="Style guide sections" className="flex flex-wrap gap-2 text-sm">
          {parts.map(([id, title]) => <a key={id} href={`#${id}`} className="inline-flex min-h-11 items-center rounded-full border border-line bg-card px-4 hover:border-rose hover:text-brand">{title}</a>)}
        </nav>
      </header>
      <Part id="colours" title="Colours">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
          {colours.map((c) => (
            <div key={c} className="text-sm">
              <div className="h-16 rounded-2xl border border-line" style={{ background: `var(--${c})` }} />
              <code>--{c}</code>
            </div>
          ))}
        </div>
      </Part>
      <Part id="type" title="Text">
        <p className="font-display text-4xl text-brand">Page title</p>
        <p lang="hi" className="font-display text-3xl text-brand">हमारा शहर, हमारी ज़िम्मेदारी</p>
        <p className="text-lg font-semibold">Section title</p>
        <p>Normal text</p>
        <p className="text-sm text-ink-2">Small text</p>
        <p lang="hi" className="text-lg">अपने वार्ड की समस्या दर्ज करें</p>
        <p className="font-mono">JNN-0012130</p>
      </Part>
      <Part id="city" title="Pink City">
        <div className="dusk overflow-hidden rounded-3xl"><div className="jaali px-6 pt-8"><p className="font-display text-2xl">Every lamp is a solved complaint</p><Palace lit={90} className="mx-auto mt-6 w-full max-w-xl" /></div></div>
        <div aria-hidden="true" className="arches" />
        <div className="flex flex-wrap items-center gap-4"><Logo size={56} />{(["lamp", "bin", "drop", "road", "tree", "paw"] as const).map((x) => <ArchIcon key={x} icon={x} />)}</div>
      </Part>
      <Part id="buttons" title="Buttons">
        <div className="flex flex-wrap gap-2">
          <Button kind="primary">Primary</Button>
          <Button>Secondary</Button>
          <Button kind="danger">Danger</Button>
          <Button loading>Saving</Button>
          <Button disabled>Disabled</Button>
        </div>
      </Part>
      <Part id="badges" title="Status badges">
        <div className="flex flex-wrap gap-2">{tones.map(([t, l]) => <Badge key={t} tone={t}>{l}</Badge>)}</div>
      </Part>
      <Part id="forms" title="Forms">
        <div className="grid gap-4 md:grid-cols-3">
          <Field label="Full name" help="The name we should use"><input className={control} /></Field>
          <Field label="Mobile number" error="Enter 10 digits">
            <input className={control} aria-invalid="true" defaultValue="12345" inputMode="numeric" />
          </Field>
          <Field label="Category">
            <select className={control}><option>Street light</option><option>Cleaning</option></select>
          </Field>
        </div>
        <div className="grid gap-4 md:grid-cols-3"><Check defaultChecked>I agree</Check><Stars name="sample" legend="Stars" /><div className="flex"><FilePick text="Add photo" /></div></div>
      </Part>
      <Part id="choices" title="Choices and steps"><Choices />
      </Part>
      <Part id="cards" title="Cards and progress">
        <div className="grid gap-3 md:grid-cols-2">
          <Kpi icon="check" tone="closed" label="Closed (sample)" value={42} help="This month" />
          <Card title="Progress (sample)"><Progress value={60} label="Sample progress" /></Card>
        </div>
      </Part>
      <Part id="time" title="Timeline, questions, empty and loading">
        <div className="grid gap-4 md:grid-cols-2">
          <Card><Timeline items={[{ icon: "form", title: "Sent", text: "Today, 10:30" }, { icon: "user", title: "Worker chosen", text: "Today, 10:31" }, { icon: "check", title: "Work finished", text: "Today, 16:05" }]} /></Card>
          <div className="space-y-4"><Fold title="A question that opens">The answer.</Fold><Empty icon="list" text="Nothing here yet." /></div>
          <Loading text="Please wait (sample)" /><Loading rows text="Please wait (sample)" />
        </div>
      </Part>
      <Part id="table" title="Table and message">
        <p className="text-sm text-ink-2">Click a heading to sort. Tick a row, then hide it to see a message with Undo.</p>
        <SampleTable
          rows={[
            { id: "TEST-002", values: { id: "TEST-002", problem: "Road", status: "Closed", worker: "Test worker A" } },
            { id: "TEST-001", values: { id: "TEST-001", problem: "Drain", status: "To do", worker: "Needs worker" } },
          ]}
        />
      </Part>
      <Part id="overlays" title="Pop-ups">
        <div className="flex flex-wrap gap-2">
          <Overlay kind="modal" openLabel="Open pop-up" title="Assign worker?">Press Escape to close.</Overlay>
          <Overlay kind="drawer" openLabel="Open side panel" title="Complaint details">Press Escape to close.</Overlay>
        </div>
        <Questions />
      </Part>
      <Part id="rules" title="Rules">
        <ul className="list-disc space-y-1 pl-5 marker:text-[var(--gold)]">
          <li>Colour is never the only sign. Always add words.</li>
          <li>Everything works with the keyboard.</li>
          <li>Public buttons are at least 48 pixels tall.</li>
          <li>Public text is in Hindi and English.</li>
          <li>Nobody can drag a complaint to Closed.</li>
        </ul>
      </Part>
    </div>
  );
}
