import React from "react";

export function PageContainer({ children }: { children: React.ReactNode }) {
  return (
    <main className="flex-1 overflow-auto">
      <div className="mx-auto max-w-7xl px-6 py-6">
        {children}
      </div>
    </main>
  );
}
