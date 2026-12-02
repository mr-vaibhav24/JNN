import { notFound, redirect } from "next/navigation";

export default function DevHome() {
  if (process.env.NODE_ENV === "production") notFound();
  redirect("/dev/roadmap");
}
