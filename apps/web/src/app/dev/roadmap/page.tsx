import { readFile } from "node:fs/promises";
import path from "node:path";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { parseRoadmap } from "@/lib/roadmap";
import { RoadmapView } from "./view";

export default async function RoadmapPage() {
  if (process.env.NODE_ENV === "production") notFound();
  await connection();
  const file = path.join(process.cwd(), "..", "..", "docs", "ROADMAP.md");
  return <RoadmapView tickets={parseRoadmap(await readFile(file, "utf8"))} />;
}
