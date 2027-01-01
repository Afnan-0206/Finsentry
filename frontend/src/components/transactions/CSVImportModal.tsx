import { useEffect, useState } from 'react';
import { X, Download, AlertCircle } from 'lucide-react';
import { api } from '../../services/api';
import type { CSVImportPreview, CSVImportResponse } from '../../types';

interface CSVImportModalProps {
  isOpen: boolean;
  onClose: () => void;
  onImportSuccess: () => void;
}

const fieldStyle = 'w-full rounded-md border border-neutral-600 bg-neutral-900 px-3 py-2 text-sm text-neutral-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-emerald-400';
const actionStyle = 'rounded-md bg-emerald-300 px-4 py-2.5 text-sm font-semibold text-neutral-950 hover:bg-emerald-200 disabled:opacity-40 disabled:cursor-not-allowed';

export function CSVImportModal({ isOpen, onClose, onImportSuccess }: CSVImportModalProps) {
  const [file, setFile] = useState<File | null>(null);
  const [mode, setMode] = useState('');
  const [format, setFormat] = useState('');
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState<CSVImportPreview | null>(null);
  const [result, setResult] = useState<CSVImportResponse | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [error, setError] = useState('');
  const resetReview = () => { setPreview(null); setResult(null); setConfirmed(false); setError(''); };
  useEffect(() => { if (!isOpen) { setFile(null); setMode(''); setFormat(''); resetReview(); } }, [isOpen]);
  if (!isOpen) return null;

  async function review() {
    if (!file || !mode || !format || busy) return;
    setBusy(true); resetReview();
    try { setPreview(await api.previewTransactionsCSV(file, mode, format)); }
    catch (err: any) { setError(typeof err?.response?.data?.detail === 'string' ? err.response.data.detail : 'Preview failed. Check the file and connection.'); }
    finally { setBusy(false); }
  }
  async function commit() {
    if (!file || !preview || !confirmed || busy) return;
    setBusy(true); setError('');
    try {
      const response = await api.importTransactionsCSV(file, mode, format, preview.review_token);
      setResult(response); setConfirmed(false);
      if (response.imported_count > 0) onImportSuccess();
    } catch (err: any) { setError(typeof err?.response?.data?.detail === 'string' ? err.response.data.detail : 'Save status is unknown. You can retry this same review safely.'); }
    finally { setBusy(false); }
  }
  function sample() {
    const content = 'Date,Merchant,Description,Amount,Type,Reference\n2026-03-01,Example Shop,Example purchase,150.25,expense,DEMO-001\n2026-03-01,Example Shop,Second purchase,150.25,expense,DEMO-002\n2026-03-02,Example Employer,Example income,2000.00,income,DEMO-003\n';
    const url = URL.createObjectURL(new Blob([content], {type: 'text/csv;charset=utf-8'}));
    const link = document.createElement('a'); link.href = url; link.download = 'synthetic-transactions.csv'; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6">
      <div className="absolute inset-0 bg-black/75" onClick={() => !busy && onClose()} />
      <section role="dialog" aria-modal="true" aria-labelledby="csv-import-title" className="relative flex max-h-[92vh] w-full max-w-3xl flex-col overflow-hidden rounded-xl border border-neutral-700 bg-neutral-950 text-neutral-100 shadow-2xl">
        <header className="flex items-start justify-between gap-3 border-b border-neutral-800 px-5 py-4">
          <div>
            <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-emerald-300">Transactions / Statement import</p>
            <h2 id="csv-import-title" className="text-xl font-semibold">Review your bank statement</h2>
            <p className="mt-1 text-sm text-neutral-400">Choose how the bank represents money and dates, then review what will be saved.</p>
          </div>
          <button type="button" aria-label="Close import" disabled={busy} onClick={onClose} className="rounded-md p-2 hover:bg-neutral-800"><X className="h-5 w-5" /></button>
        </header>
        <div className="overflow-y-auto px-5 py-4 space-y-5">
          <div className="space-y-2">
            <label htmlFor="csv-file" className="block text-sm font-medium">1. Select a UTF-8 CSV</label>
            <input id="csv-file" type="file" accept=".csv,text/csv" disabled={busy} className={fieldStyle} onChange={e => {
              resetReview(); const selected = e.target.files?.[0] ?? null;
              if (selected && (!selected.name.toLowerCase().endsWith('.csv') || selected.size > 1024 * 1024)) { setFile(null); setError('Choose a CSV of 1 MiB or less.'); return; }
              setFile(selected);
            }} />
            <p className="text-xs text-neutral-400">Up to 1,000 rows. Amounts must be plain decimals with at most two decimal places.</p>
            <button type="button" onClick={sample} className="inline-flex items-center gap-2 text-sm text-emerald-300 underline underline-offset-2"><Download className="h-4 w-4" /> Download synthetic sample</button>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label htmlFor="csv-mode" className="block text-sm font-medium">2. Amount convention</label>
              <select id="csv-mode" disabled={busy} className={fieldStyle} value={mode} onChange={e => {setMode(e.target.value); resetReview();}}>
                <option value="">Choose convention</option>
                <option value="explicit_type">Positive amount + income/expense type</option>
                <option value="positive_income">Signed amount: positive income / negative expense</option>
                <option value="positive_expense">Signed amount: positive expense / negative income</option>
                <option value="debit_credit">Separate debit and credit columns</option>
              </select>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="csv-format" className="block text-sm font-medium">3. Date format</label>
              <select id="csv-format" disabled={busy} className={fieldStyle} value={format} onChange={e => {setFormat(e.target.value); resetReview();}}>
                <option value="">Choose date format</option>
                <option value="iso">YYYY-MM-DD</option><option value="day_first">DD/MM/YYYY</option><option value="month_first">MM/DD/YYYY</option>
              </select>
            </div>
          </div>
          <button type="button" className="rounded-md border border-neutral-500 px-4 py-2 text-sm font-semibold hover:bg-neutral-800 disabled:opacity-50" disabled={!file || !mode || !format || busy} onClick={review}>{busy && !preview ? 'Checking…' : 'Preview statement'}</button>
          {error && <div role="alert" className="flex gap-2 rounded-md border border-rose-600/60 bg-rose-950/30 p-3 text-sm text-rose-200"><AlertCircle className="h-4 w-4 shrink-0" />{error}</div>}
          {preview && !result && <section aria-label="Review transactions" className="space-y-3">
            <h3 className="text-base font-semibold">4. Review before saving</h3>
            <dl className="grid grid-cols-3 gap-2 text-sm">
              {([['Ready', preview.ready_count], ['Duplicate', preview.duplicate_count], ['Rejected', preview.rejected_count]] as const).map(([label, count]) => <div key={label} className="rounded-md border border-neutral-700 p-3"><dt className="text-xs text-neutral-400">{label}</dt><dd className="mt-1 text-xl font-semibold tabular-nums">{count}</dd></div>)}
            </dl>
            <div tabIndex={0} className="max-h-72 overflow-auto rounded-md border border-neutral-700">
              <table className="w-full min-w-[34rem] text-left text-sm">
                <thead className="sticky top-0 bg-neutral-800 text-neutral-300"><tr>{['Row','Date / merchant','Amount / type','Result'].map(h => <th key={h} scope="col" className="p-2 font-medium">{h}</th>)}</tr></thead>
                <tbody>{preview.rows.map(row => <tr key={row.row} className="border-t border-neutral-800 align-top">
                  <td className="p-2 tabular-nums">{row.row}</td>
                  <td className="p-2">{row.transaction?.merchant ?? '—'}<div className="text-xs text-neutral-400">{row.transaction?.transaction_date}{row.transaction?.reference ? ' · ' + row.transaction.reference : ''}</div></td>
                  <td className="p-2">{row.transaction ? '₹' + row.transaction.amount.toLocaleString('en-IN') : '—'}<div className="text-xs text-neutral-400">{row.transaction?.transaction_type}</div></td>
                  <td className="p-2"><span className={row.status === 'ready' ? 'text-emerald-300' : row.status === 'rejected' ? 'text-rose-300' : 'text-amber-200'}>{row.status}</span><div className="text-xs text-neutral-400">{row.reason}</div></td>
                </tr>)}</tbody>
              </table>
            </div>
            <label className="flex items-start gap-2 text-sm"><input type="checkbox" checked={confirmed} disabled={!preview.ready_count || busy} onChange={e => setConfirmed(e.target.checked)} className="mt-1 accent-emerald-400" />I reviewed the dates, amounts and transaction types. Import only the ready rows.</label>
            {preview.ready_count === 0 && <p className="text-sm text-neutral-400">Nothing new is ready to import.</p>}
          </section>}
          {result && <div role="status" className="rounded-md border border-emerald-700/80 bg-emerald-950/20 p-4 space-y-2">
            <h3 className="font-semibold">Import complete</h3>
            <p className="text-sm">{result.imported_count} saved · {result.duplicate_count} duplicates · {result.rejected_count} rejected.</p>
            {result.errors.length > 0 && <ul className="max-h-32 overflow-auto space-y-1 text-sm text-neutral-300">{result.errors.map(message => <li key={message}>{message}</li>)}</ul>}
          </div>}
        </div>
        <footer className="flex flex-wrap items-center justify-end gap-3 border-t border-neutral-800 px-5 py-4">
          <button disabled={busy} onClick={onClose} className="rounded-md border border-neutral-600 px-4 py-2 text-sm hover:bg-neutral-800">{result ? 'Done' : 'Close'}</button>
          {!result && <button className={actionStyle} disabled={!confirmed || !preview?.ready_count || busy} onClick={commit}>{busy && preview ? 'Saving…' : `Import ${preview?.ready_count ?? 0} reviewed rows`}</button>}
        </footer>
      </section>
    </div>
  );
}
