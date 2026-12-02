import type { ReactNode } from "react";
import { SampleTable } from "../dashboard/sample-table";
import { Overlay } from "@/components/polaris/overlay";
import { Badge, Button, Card, control, Field, Kpi, Progress, type Tone } from "@/components/polaris/ui";

const colours = ["canvas", "card", "subdued", "sidebar", "line", "ink", "ink-2", "brand", "brand-jaipur"];
const tones: [Tone, string][] = [
  ["todo", "To do"], ["progress", "In progress"], ["approval", "Waiting for citizen"],
  ["closed", "Closed"], ["delayed", "Delayed"], ["neutral", "Auto-closed"],
];
const parts = [
  ["colours", "Colours"], ["type", "Text"], ["buttons", "Buttons"], ["badges", "Status badges"], ["forms", "Forms"],
  ["cards", "Cards and progress"], ["table", "Table and message"], ["overlays", "Pop-up and side panel"], ["rules", "Rules"],
];

function Part({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section id={id} className="scroll-mt-6 space-y-3">
      <h2 className="text-lg font-semibold">{title}</h2>
      {children}
    </section>
  );
}

export default function StyleGuide() {
  return (
    <div className="space-y-10">
      <header className="space-y-3">
        <h1 className="text-2xl font-semibold">Style guide</h1>
        <p className="text-ink-2">Use these parts on every page. Add a new part here before you use it.</p>
        <nav aria-label="Style guide sections" className="flex flex-wrap gap-3 text-sm underline">
          {parts.map(([id, title]) => <a key={id} href={`#${id}`}>{title}</a>)}
        </nav>
      </header>
      <Part id="colours" title="Colours">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
          {colours.map((c) => (
            <div key={c} className="text-sm">
              <div className="h-14 rounded-lg border border-line" style={{ background: `var(--${c})` }} />
              <code>--{c}</code>
            </div>
          ))}
        </div>
      </Part>
      <Part id="type" title="Text">
        <p className="text-2xl font-semibold">Page title</p>
        <p className="text-lg font-semibold">Section title</p>
        <p>Normal text</p>
        <p className="text-sm text-ink-2">Small text</p>
        <p lang="hi" className="text-lg">अपने वार्ड की समस्या दर्ज करें</p>
        <p className="font-mono">JNN-0012130</p>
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
      </Part>
      <Part id="cards" title="Cards and progress">
        <div className="grid gap-3 md:grid-cols-2">
          <Kpi label="Closed (sample)" value={42} />
          <Card title="Progress (sample)"><Progress value={60} label="Sample progress" /></Card>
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
      <Part id="overlays" title="Pop-up and side panel">
        <div className="flex flex-wrap gap-2">
          <Overlay kind="modal" openLabel="Open pop-up" title="Assign worker?">Press Escape to close.</Overlay>
          <Overlay kind="drawer" openLabel="Open side panel" title="Complaint details">Press Escape to close.</Overlay>
        </div>
      </Part>
      <Part id="rules" title="Rules">
        <ul className="list-disc space-y-1 pl-5">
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
