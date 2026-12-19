"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import { Icon } from "@/lib/icons";
import { signOut } from "@/lib/recruiter";

import "./recruiter.css";

const NAV = [
  { href: "/recruiter", label: "Interviews", icon: "users", on: (p: string) => p === "/recruiter" || p.startsWith("/recruiter/interviews") },
  { href: "/recruiter/roles/new", label: "Roles", icon: "briefcase", on: (p: string) => p.startsWith("/recruiter/roles") },
] as const;

export default function RecruiterLayout({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  if (path.startsWith("/recruiter/sign-in")) return children;
  return (
    <div className="app">
      <aside className="nav">
        <div className="brand">intervox</div>
        {NAV.map((n) => (
          <Link key={n.href} href={n.href} className={n.on(path) ? "on" : ""}>
            <Icon name={n.icon} />
            {n.label}
          </Link>
        ))}
        <button className="btn ghost sm" style={{ marginTop: "auto" }} onClick={() => signOut().finally(() => router.replace("/recruiter/sign-in"))}>
          Sign out
        </button>
      </aside>
      <main className="work">{children}</main>
    </div>
  );
}
