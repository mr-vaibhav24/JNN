"use client";
import { useState } from "react";
import { DataTable, type Row } from "@/components/polaris/data-table";
import { useToast } from "@/components/polaris/toast";
import { Button } from "@/components/polaris/ui";

const columns = [
  { key: "id", label: "Ticket" },
  { key: "problem", label: "Problem" },
  { key: "status", label: "Status" },
  { key: "worker", label: "Worker" },
];

/** Shows sorting, ticking rows, and a message with Undo. Nothing is saved. */
export function SampleTable({ rows }: { rows: Row[] }) {
  const [hidden, setHidden] = useState<string[]>([]);
  const toast = useToast();
  return (
    <DataTable
      label="Sample complaints"
      columns={columns}
      rows={rows.filter((r) => !hidden.includes(r.id))}
      actions={(ids, clear) => (
        <Button
          onClick={() => {
            setHidden((old) => [...old, ...ids]);
            clear();
            toast(`Hidden: ${ids.length}`, () => setHidden((old) => old.filter((id) => !ids.includes(id))));
          }}
        >
          Hide selected
        </Button>
      )}
    />
  );
}
