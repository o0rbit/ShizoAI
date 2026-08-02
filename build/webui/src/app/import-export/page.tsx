'use client';
import { ArrowDownToLine, ArrowUpFromLine, FileText } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { ProtectedPage } from "@/components/ProtectedPage";
function InnerImportExportPage() {
 const router=useRouter();
 return <main className="p-6 max-w-5xl mx-auto"><header><h1 className="text-2xl font-semibold">import / export</h1><p className="mt-2 opacity-70">Manual Markdown exchange using the same formats as auto-import</p></header>
 <div className="grid gap-4 md:grid-cols-2 mt-8">
  <button type="button" onClick={()=>router.push('/import')} className="text-left border border-[var(--border)] rounded-lg p-6 hover:border-[var(--accent)] transition-colors"><ArrowDownToLine className="mb-4" size={28}/><h2 className="text-lg font-semibold">Import Markdown</h2><p className="mt-2 opacity-70">Import crew templates and knowledge Markdown into the auto-import stores.</p></button>
  <button type="button" onClick={()=>router.push('/export')} className="text-left border border-[var(--border)] rounded-lg p-6 hover:border-[var(--accent)] transition-colors"><ArrowUpFromLine className="mb-4" size={28}/><h2 className="text-lg font-semibold">Export Markdown</h2><p className="mt-2 opacity-70">Download crew templates or knowledge entries as portable Markdown.</p></button>
 </div><div className="mt-6 flex items-center gap-2 text-sm opacity-60"><FileText size={16}/> Markdown is the canonical interchange format.</div></main>;
}


export default function ImportExportPage() {
  return (
    <ProtectedPage>
      <InnerImportExportPage />
    </ProtectedPage>
  );
}