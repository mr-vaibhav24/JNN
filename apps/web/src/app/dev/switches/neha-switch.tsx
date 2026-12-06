"use client";

import { useEffect, useState } from "react";
import { Card } from "@/components/polaris/ui";
import { useToast } from "@/components/polaris/toast";
import { api } from "@/lib/api";
import { forgetSwitches, loadSwitches } from "@/lib/switches";

/** Neha on or off. When off, the website hides her and the server refuses new calls. */
export function NehaSwitch() {
  const toast = useToast();
  const [on, setOn] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let active = true;
    forgetSwitches();
    loadSwitches().then((s) => { if (active) setOn(s.neha !== false); });
    return () => { active = false; };
  }, []);

  async function flip() {
    if (on === null) return;
    setBusy(true);
    try {
      await api(`/dev/switches/neha`, { login: true, body: { on: !on } });
      forgetSwitches();
      setOn(!on);
      toast(!on ? "Neha is on" : "Neha is off");
    } catch {
      toast("Could not change it. Are you logged in as a developer admin?");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Neha, the voice assistant" icon="mic">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="max-w-xl text-sm text-ink-2">
          When off, the website hides every link to Neha and new calls are refused. Calls already going on are not cut.
        </p>
        <button type="button" role="switch" aria-checked={on === true} aria-label="Neha" disabled={on === null || busy} onClick={flip}
          className="group flex min-h-11 items-center gap-3 rounded-full px-1 font-medium disabled:opacity-60">
          <span className={`relative h-7 w-12 rounded-full transition-colors ${on ? "bg-[var(--closed)]" : "bg-[var(--line-strong)]"}`}>
            <span className={`absolute top-1 size-5 rounded-full bg-white shadow transition-[left] ${on ? "left-6" : "left-1"}`} />
          </span>
          {on === null ? "…" : on ? "On" : "Off"}
        </button>
      </div>
    </Card>
  );
}
