import { NextResponse, type NextRequest } from "next/server";
import { pageRules } from "@/lib/csp";

/** Gives every page a new one-time code. Only scripts with that code may run. */
export function proxy(request: NextRequest) {
  const nonce = Buffer.from(crypto.getRandomValues(new Uint8Array(16))).toString("base64");
  const rules = pageRules(nonce, process.env.NODE_ENV !== "production");
  const headers = new Headers(request.headers);
  headers.set("Content-Security-Policy", rules); // Next.js reads the code from here
  const response = NextResponse.next({ request: { headers } });
  response.headers.set("Content-Security-Policy", rules);
  return response;
}

export const config = { matcher: ["/((?!api/|_next/static|_next/image|icon.svg|list.css).*)"] };
