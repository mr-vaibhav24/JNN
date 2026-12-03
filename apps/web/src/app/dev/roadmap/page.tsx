import { readFile } from "node:fs/promises";
import path from "node:path";
import { connection } from "next/server";
import { Empty } from "@/components/polaris/ui";
import { parseRoadmap } from "@/lib/roadmap";
import { RoadmapView } from "./view";

export default async function RoadmapPage() {
  await connection();
  const file = path.join(process.cwd(), "..", "..", "docs", "ROADMAP.md");
  const text = await readFile(file, "utf8").catch(() => null);
  if (text === null) return <Empty icon="map" text="The roadmap file is not on this server." />;
  return <RoadmapView tickets={parseRoadmap(text)} />;
}
