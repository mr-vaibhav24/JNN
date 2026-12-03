import type { IconName } from "@/components/icon";
import type { Messages } from "./messages";

type Item = { href: string; text: string; icon: IconName };
export type Group = { name: string; items: Item[] };

/** The staff menu. Admins get more; the server checks every page again. */
export function staffMenu(t: Messages, admin: boolean): Group[] {
  const groups: Group[] = [
    {
      name: t.groupWork,
      items: [
        { href: "/staff/overview", text: t.overview, icon: "home" },
        { href: "/staff", text: t.staffTitle, icon: "list" },
        { href: "/staff/callbacks", text: t.callbacks, icon: "phone" },
        { href: "/staff/messages", text: t.messages, icon: "chat" },
      ],
    },
    {
      name: t.groupWard,
      items: [
        { href: "/staff/workers", text: t.workers, icon: "tools" },
        { href: "/staff/directory", text: t.people, icon: "users" },
        { href: "/staff/events", text: t.events, icon: "news" },
        { href: "/staff/surveys", text: t.surveys, icon: "form" },
        { href: "/staff/reports", text: t.reports, icon: "chart" },
      ],
    },
  ];
  if (admin) {
    groups.push({
      name: t.groupCity,
      items: [
        { href: "/staff/city", text: t.city, icon: "map" },
        { href: "/staff/parshads", text: t.parshads, icon: "badge" },
        { href: "/staff/limits", text: t.limits, icon: "clock" },
        { href: "/staff/keeping", text: t.keepTimes, icon: "lock" },
        { href: "/staff/activity", text: t.activity, icon: "history" },
      ],
    });
  }
  return groups;
}
