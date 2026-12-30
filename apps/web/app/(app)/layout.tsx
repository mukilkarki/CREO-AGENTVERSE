"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Activity, Bot, Cpu, LayoutDashboard, LogOut } from "lucide-react";
import { api } from "@/lib/api";
import { State } from "@/components/ui";

const NAV = [
  { href: "/dashboard", label: "Command", icon: LayoutDashboard },
  { href: "/agents", label: "Agents", icon: Bot },
  { href: "/models", label: "Models", icon: Cpu },
  { href: "/activity", label: "Activity", icon: Activity },
];

export default function Shell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/auth/me").then(() => setReady(true))
      .catch((e) => (e.status === 401 ? router.replace("/login") : setError(e.message)));
  }, [router]);

  async function logout() {
    await api("/auth/logout", "POST").then(() => router.replace("/login")).catch((e) => setError(e.message));
  }

  const links = NAV.map(({ href, label, icon: Icon }) => (
    <Link key={href} href={href} aria-current={path.startsWith(href) ? "page" : undefined}
      className={`flex flex-1 flex-col items-center gap-1 rounded-xl p-2 text-xs md:flex-none md:flex-row md:gap-3 md:p-3 md:text-sm
        ${path.startsWith(href) ? "bg-blue/15 text-cyan" : "text-muted hover:text-white"}`}>
      <Icon size={20} aria-hidden /> {label}
    </Link>
  ));

  return (
    <div className="md:flex">
      <aside className="sticky top-0 hidden h-dvh w-56 shrink-0 flex-col gap-1 border-r border-line p-3 md:flex">
        <p className="p-3 font-display font-semibold">CREO <span className="text-cyan">AGENTVERSE</span></p>
        {links}
        <button onClick={logout} className="btn mt-auto"><LogOut size={16} /> Sign out</button>
      </aside>
      <header className="flex items-center justify-between border-b border-line px-4 py-2 md:hidden">
        <p className="font-display font-semibold">CREO <span className="text-cyan">AGENTVERSE</span></p>
        <button onClick={logout} className="btn" aria-label="Sign out"><LogOut size={16} /></button>
      </header>
      <main className="mx-auto w-full max-w-5xl min-w-0 space-y-4 p-4 pb-28 md:p-8">
        {error && <State error={error} />}
        {ready ? children : <State loading={!error} />}
      </main>
      <nav className="fixed inset-x-0 bottom-0 z-10 flex gap-1 border-t border-line bg-panel p-1 md:hidden">{links}</nav>
    </div>
  );
}
