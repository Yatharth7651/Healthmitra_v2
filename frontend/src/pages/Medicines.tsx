import React, { useEffect, useState } from 'react';
import { Pill, Search, ShieldAlert, AlertTriangle, CheckCircle2, Info, ArrowRightLeft } from 'lucide-react';
import { api, getApiErrorMessage } from '../services/api';

interface MedicineItem {
  key: string;
  name: string;
  category: string;
  brand_examples: string[];
  common_uses: string[];
  type: string;
  safety_precautions: string[];
  common_warnings: string[];
  when_to_consult: string;
}

interface InteractionResult {
  medicine1: string;
  medicine2: string;
  severity: string;
  summary: string;
  guidance: string;
  disclaimer: string;
}

export default function Medicines() {
  const [medicines, setMedicines] = useState<MedicineItem[]>([]);
  const [search, setSearch] = useState('');
  const [filterType, setFilterType] = useState<'all' | 'otc' | 'prescription'>('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [disclaimer, setDisclaimer] = useState('');

  // Interaction checker
  const [med1, setMed1] = useState('paracetamol');
  const [med2, setMed2] = useState('ibuprofen');
  const [interaction, setInteraction] = useState<InteractionResult | null>(null);
  const [checking, setChecking] = useState(false);

  const loadMedicines = async (q = search, t = filterType) => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string> = {};
      if (q.trim()) params.search = q.trim();
      if (t !== 'all') params.med_type = t;
      const res = await api.get('/api/v1/medicines', { params });
      setMedicines(res.data.medicines || []);
      setDisclaimer(res.data.disclaimer || '');
    } catch (err) {
      setError(getApiErrorMessage(err, 'Unable to load medicine reference information.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMedicines();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filterType]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    loadMedicines(search, filterType);
  };

  const handleCheckInteraction = async (e: React.FormEvent) => {
    e.preventDefault();
    setChecking(true);
    setInteraction(null);
    try {
      const res = await api.get<InteractionResult>('/api/v1/medicines/interactions', {
        params: { medicine1: med1, medicine2: med2 },
      });
      setInteraction(res.data);
    } catch (err) {
      setError(getApiErrorMessage(err, 'Failed to check interaction.'));
    } finally {
      setChecking(false);
    }
  };

  const severityBadge = (sev: string) => {
    switch (sev.toLowerCase()) {
      case 'moderate':
        return 'bg-amber-100 text-amber-800 border-amber-300';
      case 'low':
        return 'bg-emerald-100 text-emerald-800 border-emerald-300';
      case 'info':
        return 'bg-blue-100 text-blue-800 border-blue-300';
      default:
        return 'bg-slate-100 text-slate-800 border-slate-300';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-teal-50/50 via-white to-slate-50 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto space-y-8">
        {/* Header */}
        <div className="text-center max-w-2xl mx-auto">
          <div className="inline-flex items-center gap-2 bg-teal-100 text-teal-800 text-xs font-bold px-3.5 py-1.5 rounded-full mb-3 border border-teal-200">
            <Pill className="h-3.5 w-3.5" /> Safe Medicine Reference
          </div>
          <h1 className="text-3xl sm:text-4xl font-black text-slate-900 tracking-tight">
            Medicine Information & Interaction Guide
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            Educational safety overview of common OTC and prescription medicines — warnings, precautions, and when to consult a doctor. No individualized dosages or prescriptions are provided.
          </p>
        </div>

        {/* Disclaimer Banner */}
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 flex items-start gap-3 text-xs sm:text-sm text-amber-900">
          <ShieldAlert className="h-5 w-5 text-amber-600 flex-shrink-0 mt-0.5" />
          <p>
            <strong>Safety Notice:</strong>{' '}
            {disclaimer ||
              'Educational reference only — NOT a prescription or dosage instruction. Always consult a qualified doctor or licensed pharmacist before taking or combining any medicine.'}
          </p>
        </div>

        {/* Interaction Checker Card */}
        <div className="bg-white rounded-3xl border border-slate-200 shadow-sm p-6">
          <div className="flex items-center gap-2 mb-4">
            <ArrowRightLeft className="h-5 w-5 text-teal-600" />
            <h2 className="text-lg font-bold text-slate-900">Basic Medicine Interaction Checker</h2>
          </div>
          <form onSubmit={handleCheckInteraction} className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              type="text"
              value={med1}
              onChange={(e) => setMed1(e.target.value)}
              placeholder="First medicine (e.g. paracetamol)"
              className="px-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-teal-400 outline-none"
              required
            />
            <input
              type="text"
              value={med2}
              onChange={(e) => setMed2(e.target.value)}
              placeholder="Second medicine (e.g. ibuprofen)"
              className="px-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-teal-400 outline-none"
              required
            />
            <button
              type="submit"
              disabled={checking}
              className="bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white font-bold text-sm rounded-xl px-5 py-2.5 shadow-sm transition active:scale-95 disabled:opacity-60"
            >
              {checking ? 'Checking...' : 'Check Reference Note'}
            </button>
          </form>

          {interaction && (
            <div className="mt-4 p-4 rounded-2xl bg-slate-50 border border-slate-200 space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className={`text-xs font-bold uppercase px-2.5 py-0.5 rounded-full border ${severityBadge(interaction.severity)}`}>
                  {interaction.severity}
                </span>
                <span className="text-sm font-bold text-slate-800">
                  {interaction.medicine1} + {interaction.medicine2}
                </span>
              </div>
              <p className="text-sm text-slate-700">{interaction.summary}</p>
              <p className="text-xs text-teal-800 font-medium">{interaction.guidance}</p>
            </div>
          )}
        </div>

        {/* Search & Filter */}
        <div className="flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
          <form onSubmit={handleSearch} className="flex gap-2 flex-1 max-w-xl">
            <div className="relative flex-1">
              <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search medicine name, brand example, or symptom..."
                className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 bg-white text-sm focus:ring-2 focus:ring-teal-400 outline-none"
              />
            </div>
            <button
              type="submit"
              className="px-4 py-2.5 bg-slate-900 text-white rounded-xl text-sm font-semibold hover:bg-slate-800 transition"
            >
              Search
            </button>
          </form>

          <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-bold gap-1 self-start">
            {(['all', 'otc', 'prescription'] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setFilterType(tab)}
                className={`px-3 py-1.5 rounded-lg capitalize transition ${
                  filterType === tab ? 'bg-white text-teal-700 shadow-sm' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {tab === 'all' ? 'All' : tab === 'otc' ? 'OTC' : 'Prescription Only'}
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-4 text-sm">{error}</div>
        )}

        {/* Cards */}
        {loading ? (
          <div className="text-center py-12 text-slate-500 text-sm">Loading medicine safety reference...</div>
        ) : medicines.length === 0 ? (
          <div className="text-center py-12 bg-white rounded-2xl border border-slate-200">
            <Info className="h-8 w-8 text-slate-400 mx-auto mb-2" />
            <p className="text-slate-700 font-semibold">No matching entries found.</p>
            <p className="text-xs text-slate-500 mt-1">Consult a pharmacist or doctor for medicines not listed here.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {medicines.map((med) => {
              const isRx = med.type.toLowerCase().includes('prescription');
              return (
                <div
                  key={med.key}
                  className="bg-white rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition p-5 flex flex-col gap-3"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-bold text-slate-900 text-base">{med.name}</h3>
                      <p className="text-xs text-slate-500">{med.category}</p>
                    </div>
                    <span
                      className={`text-[10px] font-bold px-2.5 py-1 rounded-full uppercase whitespace-nowrap border ${
                        isRx
                          ? 'bg-red-50 text-red-700 border-red-200'
                          : 'bg-emerald-50 text-emerald-700 border-emerald-200'
                      }`}
                    >
                      {med.type}
                    </span>
                  </div>

                  <div>
                    <p className="text-[11px] font-bold text-slate-500 uppercase mb-1">Common Uses</p>
                    <div className="flex flex-wrap gap-1.5">
                      {med.common_uses.map((u) => (
                        <span key={u} className="text-xs bg-teal-50 text-teal-800 px-2 py-0.5 rounded-md font-medium">
                          {u}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div>
                    <p className="text-[11px] font-bold text-slate-500 uppercase mb-1">Safety Precautions</p>
                    <ul className="space-y-1 text-xs text-slate-700">
                      {med.safety_precautions.map((p, i) => (
                        <li key={i} className="flex items-start gap-1.5">
                          <CheckCircle2 className="h-3.5 w-3.5 text-teal-600 flex-shrink-0 mt-0.5" />
                          <span>{p}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="bg-amber-50 rounded-xl p-2.5 text-xs text-amber-900 border border-amber-100">
                    <div className="flex items-center gap-1 font-bold mb-0.5">
                      <AlertTriangle className="h-3.5 w-3.5 text-amber-600" /> Warnings
                    </div>
                    <p>{med.common_warnings.join(' • ')}</p>
                  </div>

                  <p className="text-[11px] text-slate-500 mt-auto pt-2 border-t border-slate-100">
                    <strong className="text-slate-700">When to consult:</strong> {med.when_to_consult}
                  </p>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
