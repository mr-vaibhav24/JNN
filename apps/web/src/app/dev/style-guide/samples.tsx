"use client";

import { useState } from "react";
import { useAsk, useToast } from "@/components/polaris/toast";
import { Button, Segment, StepRow } from "@/components/polaris/ui";

/** Parts that need a press. Nothing is saved. */
export function Choices() {
  const [view, setView] = useState("List");
  const [at, setAt] = useState(2);
  return (
    <>
      <Segment label="View (sample)" value={view} onChange={setView} options={[["List", "List"], ["Board", "Board"], ["Map", "Map"]]} />
      <StepRow label="Steps (sample)" names={["What", "Where", "Who", "Check"]} done={at} at={at} onPick={setAt} />
      <Button onClick={() => setAt(Math.min(3, at + 1))}>Next step</Button>
    </>
  );
}

export function Questions() {
  const ask = useAsk();
  const toast = useToast();
  return (
    <div className="flex flex-wrap gap-2">
      <Button kind="danger" onClick={async () => toast((await ask("This is only a sample.")) ? "You said yes." : "You said no.")}>Ask first</Button>
      <Button onClick={() => toast("Saved.", () => toast("Taken back."))}>Show a message</Button>
    </div>
  );
}
