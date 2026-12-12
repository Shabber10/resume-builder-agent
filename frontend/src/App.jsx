import React, { useState } from "react";
import {
  Award,
  Briefcase,
  Code2,
  Download,
  ExternalLink,
  FileText,
  Github,
  GraduationCap,
  Linkedin,
  Link2,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
  User,
} from "lucide-react";

const INITIAL_FORM = {
  name: "",
  email: "",
  phone: "",
  location: "",
  github: "",
  linkedin: "",
  leetcode: "",
  portfolio: "",
  credly: "",
  target_role: "Full Stack / AI Developer",
  tailor_mode: "jd",
  job_description: "",
  objective: "",
  education: [{ institution: "", degree: "", year: "2022 – 2026" }],
  skills: {
    languages: "",
    frontend: "",
    backend: "",
    databases: "",
    ai_automation: "",
    tools: "",
  },
  internship: {
    company: "",
    role: "",
    location: "",
    duration: "",
    bullets: [""],
  },
  projects: [],
  certifications: "",
  achievements: "",
};

export default function App() {
  const [form, setForm] = useState(INITIAL_FORM);
  const [pastedText, setPastedText] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [mobileView, setMobileView] = useState("builder"); // "builder" | "preview"
  const [statusMsg, setStatusMsg] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [pdfUrl, setPdfUrl] = useState("");
  const [pdfFilename, setPdfFilename] = useState("");
  const [matchedKeywords, setMatchedKeywords] = useState([]);

  async function handleAnalyzeLinks() {
    setAnalyzing(true);
    setErrorMsg("");
    setStatusMsg("");
    try {
      const res = await fetch("/api/analyze-links", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          github: form.github,
          linkedin: form.linkedin,
          leetcode: form.leetcode,
          portfolio: form.portfolio,
          pasted_text: pastedText,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to analyze links");

      const incomingSkills = data.skills || {};
      const incomingEdu = Array.isArray(data.education) ? data.education.filter((e) => e.institution && e.degree) : [];
      const incomingInt = data.internship || {};
      const hasCurrentEdu = form.education.some((e) => e.institution.trim() && e.degree.trim());

      setForm((prev) => ({
        ...prev,
        name: prev.name || data.name || "",
        email: prev.email || data.email || "",
        phone: prev.phone || data.phone || "",
        location: prev.location || data.location || "",
        github: data.github || prev.github,
        linkedin: data.linkedin || prev.linkedin,
        portfolio: prev.portfolio || data.portfolio || "",
        education: !hasCurrentEdu && incomingEdu.length ? incomingEdu : prev.education,
        skills: {
          languages: prev.skills.languages || incomingSkills.languages || data.languages || "",
          frontend: prev.skills.frontend || incomingSkills.frontend || "",
          backend: prev.skills.backend || incomingSkills.backend || "",
          databases: prev.skills.databases || incomingSkills.databases || "",
          ai_automation: prev.skills.ai_automation || incomingSkills.ai_automation || "",
          tools: prev.skills.tools || incomingSkills.tools || "",
        },
        internship:
          !prev.internship.company && incomingInt.company
            ? { ...prev.internship, ...incomingInt, bullets: incomingInt.bullets?.length ? incomingInt.bullets : [""] }
            : prev.internship,
        projects: prev.projects.length ? prev.projects : data.projects || [],
        certifications: prev.certifications || data.certifications || "",
        achievements: prev.achievements || data.achievements || "",
      }));

      const notes = [];
      if (data.github_ok) notes.push(`GitHub: ${data.projects?.length || 0} projects`);
      if (data.portfolio_ok) notes.push("Portfolio parsed");
      if (data.leetcode?.ok) notes.push(`LeetCode: ${data.leetcode.total_solved} solved`);
      else if (form.leetcode.trim() && data.leetcode?.error) notes.push(data.leetcode.error);
      if (data.linkedin_status?.note && !pastedText.trim()) notes.push(data.linkedin_status.note);
      setStatusMsg(notes.join(" • ") || "Links analyzed.");
    } catch (e) {
      setErrorMsg(e.message || "Error analyzing links.");
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleGenerate(e) {
    e.preventDefault();
    setErrorMsg("");
    setStatusMsg("");

    const validEdu = form.education.filter((ed) => ed.institution.trim() && ed.degree.trim());
    if (!form.name.trim()) {
      setErrorMsg("Full Name is required.");
      return;
    }
    if (form.tailor_mode === "jd" && !form.job_description.trim()) {
      setErrorMsg("Please paste the Job Description (JD) to tailor your resume, or switch to 'General Resume (No JD)'.");
      return;
    }
    if (validEdu.length === 0) {
      setErrorMsg("Education is mandatory — please enter your Institution and Degree.");
      return;
    }

    setGenerating(true);
    try {
      const res = await fetch("/api/generate-resume", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...form, education: validEdu }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Resume generation failed.");
      setPdfUrl(`${data.pdf_url}?t=${Date.now()}`);
      setPdfFilename(data.pdf_filename);
      setMatchedKeywords(data.matched_keywords || []);
      if (!form.objective.trim() && data.objective) {
        setForm((prev) => ({ ...prev, objective: data.objective }));
      }
      setStatusMsg("1-Page ATS Resume PDF generated!");
      setMobileView("preview");
    } catch (err) {
      setErrorMsg(err.message || "Could not generate resume.");
    } finally {
      setGenerating(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      {/* Top Executive Header */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-[#0b1120] text-white px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-blue-600 shadow-md">
            <FileText className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="font-display text-base font-bold tracking-tight">ResumeBuilder AI</h1>
            <p className="text-[11px] text-slate-400">Link-Grounded 1-Page ATS Resume Agent</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <div className="flex rounded-xl bg-white/10 p-1 lg:hidden">
            <button
              type="button"
              onClick={() => setMobileView("builder")}
              className={`px-3 py-1 text-xs font-semibold rounded-lg cursor-pointer ${
                mobileView === "builder" ? "bg-indigo-600 text-white" : "text-slate-300"
              }`}
            >
              Builder
            </button>
            <button
              type="button"
              onClick={() => setMobileView("preview")}
              className={`px-3 py-1 text-xs font-semibold rounded-lg cursor-pointer ${
                mobileView === "preview" ? "bg-indigo-600 text-white" : "text-slate-300"
              }`}
            >
              PDF Preview
            </button>
          </div>

          {pdfUrl && (
            <a
              href={pdfUrl}
              download={pdfFilename}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 px-3.5 py-2 text-xs font-semibold text-white transition"
            >
              <Download className="h-3.5 w-3.5" /> Download PDF
            </a>
          )}
        </div>
      </header>

      {/* Main Split Studio */}
      <main className="flex-1 max-w-[1440px] w-full mx-auto p-4 sm:p-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Builder Column */}
        <form
          onSubmit={handleGenerate}
          className={`lg:col-span-7 space-y-5 ${mobileView === "preview" ? "hidden lg:block" : "block"}`}
        >
          {statusMsg && (
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800">
              {statusMsg}
            </div>
          )}
          {errorMsg && (
            <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700">
              {errorMsg}
            </div>
          )}

          {/* 1. Profile Links Auto-Analyzer */}
          <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Link2 className="h-4 w-4 text-indigo-600" />
                <h2 className="font-display text-sm font-bold text-slate-900">1. Profile Links (Auto-Analyze)</h2>
              </div>
              <button
                type="button"
                disabled={analyzing}
                onClick={handleAnalyzeLinks}
                className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 disabled:opacity-60 px-3.5 py-2 text-xs font-semibold text-white cursor-pointer transition"
              >
                {analyzing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5 text-indigo-300" />}
                {analyzing ? "Analyzing..." : "Analyze Links & Auto-Fill"}
              </button>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="relative">
                <Github className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  placeholder="GitHub URL or username"
                  value={form.github}
                  onChange={(e) => setForm({ ...form, github: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-xl border border-slate-300 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
                />
              </div>
              <div className="relative">
                <Linkedin className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  placeholder="LinkedIn profile URL"
                  value={form.linkedin}
                  onChange={(e) => setForm({ ...form, linkedin: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-xl border border-slate-300 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
                />
              </div>
              <div className="relative">
                <Code2 className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  placeholder="LeetCode URL or username"
                  value={form.leetcode}
                  onChange={(e) => setForm({ ...form, leetcode: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-xl border border-slate-300 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
                />
              </div>
              <div className="relative">
                <ExternalLink className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  placeholder="Portfolio / Website URL"
                  value={form.portfolio}
                  onChange={(e) => setForm({ ...form, portfolio: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-xl border border-slate-300 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
                />
              </div>
            </div>
            <textarea
              rows={2}
              placeholder="Optional: LinkedIn blocks scraping — paste your LinkedIn About / Experience / Education text here and click Analyze Links to auto-fill everything"
              value={pastedText}
              onChange={(e) => setPastedText(e.target.value)}
              className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300 bg-slate-50/50 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
            />
          </section>

          {/* 2. Target Role, JD Mode & Career Objective */}
          <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <User className="h-4 w-4 text-indigo-600" />
                <h2 className="font-display text-sm font-bold text-slate-900">2. Identity, Mode &amp; Target Job Description</h2>
              </div>
              <div className="inline-flex rounded-xl bg-slate-100 p-1">
                <button
                  type="button"
                  onClick={() => setForm({ ...form, tailor_mode: "jd" })}
                  className={`px-3 py-1 rounded-lg text-xs font-semibold cursor-pointer transition ${
                    form.tailor_mode === "jd" ? "bg-indigo-600 text-white shadow-xs" : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Tailor to JD
                </button>
                <button
                  type="button"
                  onClick={() => setForm({ ...form, tailor_mode: "general" })}
                  className={`px-3 py-1 rounded-lg text-xs font-semibold cursor-pointer transition ${
                    form.tailor_mode === "general" ? "bg-indigo-600 text-white shadow-xs" : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  General (No JD)
                </button>
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <input
                type="text"
                required
                placeholder="Full Name *"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="px-3 py-2 text-xs rounded-xl border border-slate-300"
              />
              <input
                type="text"
                placeholder="Target Role (e.g. Python Backend Developer)"
                value={form.target_role}
                onChange={(e) => setForm({ ...form, target_role: e.target.value })}
                className="px-3 py-2 text-xs rounded-xl border border-slate-300"
              />
              <input
                type="email"
                placeholder="Email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="px-3 py-2 text-xs rounded-xl border border-slate-300"
              />
              <input
                type="text"
                placeholder="Phone"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="px-3 py-2 text-xs rounded-xl border border-slate-300"
              />
              <input
                type="text"
                placeholder="City, Country"
                value={form.location}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
                className="sm:col-span-2 px-3 py-2 text-xs rounded-xl border border-slate-300"
              />
            </div>
            {form.tailor_mode === "jd" && (
              <div>
                <label className="block text-xs font-semibold text-indigo-700 mb-1">
                  Job Description (JD) * — Agent ranks projects &amp; skills to match this JD
                </label>
                <textarea
                  rows={4}
                  required
                  placeholder="Paste the full Job Description here (responsibilities, required skills, tech stack)..."
                  value={form.job_description}
                  onChange={(e) => setForm({ ...form, job_description: e.target.value })}
                  className="w-full px-3 py-2 text-xs rounded-xl border border-indigo-300 bg-indigo-50/30 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
                />
              </div>
            )}
            <textarea
              rows={2}
              placeholder="Career Objective (leave blank to auto-generate cleanly from your role, skills & education)"
              value={form.objective}
              onChange={(e) => setForm({ ...form, objective: e.target.value })}
              className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300"
            />
          </section>

          {/* 3. Education (Mandatory) */}
          <section className="rounded-2xl border border-indigo-200 bg-white p-5 shadow-xs space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <GraduationCap className="h-4 w-4 text-indigo-600" />
                <h2 className="font-display text-sm font-bold text-slate-900">
                  3. Education <span className="text-rose-600">* (Mandatory)</span>
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setForm({ ...form, education: [...form.education, { institution: "", degree: "", year: "" }] })}
                className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 cursor-pointer"
              >
                <Plus className="h-3.5 w-3.5" /> Add
              </button>
            </div>
            {form.education.map((edu, idx) => (
              <div key={idx} className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 p-3 rounded-xl bg-slate-50 border border-slate-200">
                <input
                  type="text"
                  required
                  placeholder="University / College *"
                  value={edu.institution}
                  onChange={(e) => {
                    const next = [...form.education];
                    next[idx] = { ...next[idx], institution: e.target.value };
                    setForm({ ...form, education: next });
                  }}
                  className="px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
                />
                <input
                  type="text"
                  required
                  placeholder="Degree & CGPA *"
                  value={edu.degree}
                  onChange={(e) => {
                    const next = [...form.education];
                    next[idx] = { ...next[idx], degree: e.target.value };
                    setForm({ ...form, education: next });
                  }}
                  className="px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
                />
                <div className="flex gap-2">
                  <input
                    type="text"
                    placeholder="Years (2022 – 2026)"
                    value={edu.year}
                    onChange={(e) => {
                      const next = [...form.education];
                      next[idx] = { ...next[idx], year: e.target.value };
                      setForm({ ...form, education: next });
                    }}
                    className="flex-1 min-w-0 px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
                  />
                  {form.education.length > 1 && (
                    <button
                      type="button"
                      onClick={() => setForm({ ...form, education: form.education.filter((_, i) => i !== idx) })}
                      className="p-2 text-rose-600 hover:bg-rose-50 rounded-lg cursor-pointer"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </section>

          {/* 4. Technical Skills */}
          <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs space-y-3">
            <div className="flex items-center gap-2">
              <Code2 className="h-4 w-4 text-indigo-600" />
              <h2 className="font-display text-sm font-bold text-slate-900">4. Technical Skills (Auto-filled + Editable)</h2>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {[
                ["languages", "Languages (Python, JavaScript, SQL...)"],
                ["frontend", "Frontend (React.js, HTML5, CSS3...)"],
                ["backend", "Backend & APIs (FastAPI, Node.js, REST...)"],
                ["databases", "Databases (PostgreSQL, MySQL...)"],
                ["ai_automation", "AI / Automation (Gemini, LLMs, Pytest...)"],
                ["tools", "Tools & Platforms (Git, GitHub, Docker...)"],
              ].map(([key, ph]) => (
                <input
                  key={key}
                  type="text"
                  placeholder={ph}
                  value={form.skills[key] || ""}
                  onChange={(e) => setForm({ ...form, skills: { ...form.skills, [key]: e.target.value } })}
                  className="px-3 py-2 text-xs rounded-xl border border-slate-300"
                />
              ))}
            </div>
          </section>

          {/* 5. Internship (User-Provided) */}
          <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs space-y-3">
            <div className="flex items-center gap-2">
              <Briefcase className="h-4 w-4 text-indigo-600" />
              <h2 className="font-display text-sm font-bold text-slate-900">5. Internship / Experience (Optional)</h2>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <input
                type="text"
                placeholder="Company"
                value={form.internship.company}
                onChange={(e) => setForm({ ...form, internship: { ...form.internship, company: e.target.value } })}
                className="px-3 py-2 text-xs rounded-xl border border-slate-300"
              />
              <input
                type="text"
                placeholder="Role"
                value={form.internship.role}
                onChange={(e) => setForm({ ...form, internship: { ...form.internship, role: e.target.value } })}
                className="px-3 py-2 text-xs rounded-xl border border-slate-300"
              />
              <input
                type="text"
                placeholder="Location"
                value={form.internship.location}
                onChange={(e) => setForm({ ...form, internship: { ...form.internship, location: e.target.value } })}
                className="px-3 py-2 text-xs rounded-xl border border-slate-300"
              />
              <input
                type="text"
                placeholder="Duration (e.g. Jan 2026 – Apr 2026)"
                value={form.internship.duration}
                onChange={(e) => setForm({ ...form, internship: { ...form.internship, duration: e.target.value } })}
                className="px-3 py-2 text-xs rounded-xl border border-slate-300"
              />
            </div>
            {form.internship.bullets.map((b, bi) => (
              <input
                key={bi}
                type="text"
                placeholder={`Impact bullet ${bi + 1} (include metrics if available)`}
                value={b}
                onChange={(e) => {
                  const next = [...form.internship.bullets];
                  next[bi] = e.target.value;
                  setForm({ ...form, internship: { ...form.internship, bullets: next } });
                }}
                className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300"
              />
            ))}
            <button
              type="button"
              onClick={() => setForm({ ...form, internship: { ...form.internship, bullets: [...form.internship.bullets, ""] } })}
              className="text-xs font-semibold text-indigo-600 hover:underline cursor-pointer"
            >
              + Add bullet
            </button>
          </section>

          {/* 6. Projects (GitHub Imported or Manual) */}
          <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Github className="h-4 w-4 text-indigo-600" />
                <h2 className="font-display text-sm font-bold text-slate-900">6. Projects ({form.projects.length})</h2>
              </div>
              <button
                type="button"
                onClick={() =>
                  setForm({
                    ...form,
                    projects: [...form.projects, { id: `p-${Date.now()}`, name: "", date: "2026", url: "", demo: "", bullets: [""] }],
                  })
                }
                className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 cursor-pointer"
              >
                <Plus className="h-3.5 w-3.5" /> Add Project
              </button>
            </div>
            {form.projects.map((proj, pi) => (
              <div key={proj.id || pi} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    placeholder="Project Name"
                    value={proj.name}
                    onChange={(e) => {
                      const next = [...form.projects];
                      next[pi] = { ...next[pi], name: e.target.value };
                      setForm({ ...form, projects: next });
                    }}
                    className="flex-1 min-w-0 px-3 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
                  />
                  <input
                    type="text"
                    placeholder="Date"
                    value={proj.date || ""}
                    onChange={(e) => {
                      const next = [...form.projects];
                      next[pi] = { ...next[pi], date: e.target.value };
                      setForm({ ...form, projects: next });
                    }}
                    className="w-28 px-2.5 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
                  />
                  <button
                    type="button"
                    onClick={() => setForm({ ...form, projects: form.projects.filter((_, i) => i !== pi) })}
                    className="p-1.5 text-rose-600 hover:bg-rose-50 rounded-lg cursor-pointer"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <input
                    type="text"
                    placeholder="GitHub URL"
                    value={proj.url || ""}
                    onChange={(e) => {
                      const next = [...form.projects];
                      next[pi] = { ...next[pi], url: e.target.value };
                      setForm({ ...form, projects: next });
                    }}
                    className="px-3 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
                  />
                  <input
                    type="text"
                    placeholder="Live Demo URL (optional)"
                    value={proj.demo || ""}
                    onChange={(e) => {
                      const next = [...form.projects];
                      next[pi] = { ...next[pi], demo: e.target.value };
                      setForm({ ...form, projects: next });
                    }}
                    className="px-3 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
                  />
                </div>
                {(proj.bullets || [""]).map((b, bi) => (
                  <input
                    key={bi}
                    type="text"
                    placeholder={`Project bullet ${bi + 1}`}
                    value={b}
                    onChange={(e) => {
                      const next = [...form.projects];
                      const nextB = [...(next[pi].bullets || [""])];
                      nextB[bi] = e.target.value;
                      next[pi] = { ...next[pi], bullets: nextB };
                      setForm({ ...form, projects: next });
                    }}
                    className="w-full px-3 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
                  />
                ))}
              </div>
            ))}
          </section>

          {/* 7. Certifications & Achievements */}
          <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs space-y-3">
            <div className="flex items-center gap-2">
              <Award className="h-4 w-4 text-indigo-600" />
              <h2 className="font-display text-sm font-bold text-slate-900">7. Certifications &amp; Achievements (User-Entered)</h2>
            </div>
            <textarea
              rows={2}
              placeholder="Certifications (comma-separated, e.g. Cisco Python Essentials, AWS Cloud Practitioner)"
              value={form.certifications}
              onChange={(e) => setForm({ ...form, certifications: e.target.value })}
              className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300"
            />
            <textarea
              rows={2}
              placeholder="Achievements (e.g. Hackathon Winner, LeetCode rank, Open-Source PRs)"
              value={form.achievements}
              onChange={(e) => setForm({ ...form, achievements: e.target.value })}
              className="w-full px-3 py-2 text-xs rounded-xl border border-slate-300"
            />
          </section>

          <button
            type="submit"
            disabled={generating}
            className="w-full py-3.5 px-5 rounded-2xl bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-500 hover:to-blue-500 disabled:opacity-60 text-white text-sm font-bold shadow-lg shadow-indigo-600/20 flex items-center justify-center gap-2 cursor-pointer transition"
          >
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileText className="h-4 w-4" />}
            {generating ? "Generating 1-Page ATS PDF..." : "Generate 1-Page ATS Resume PDF"}
          </button>
        </form>

        {/* Right Live PDF Preview Column */}
        <section className={`lg:col-span-5 ${mobileView === "builder" ? "hidden lg:block" : "block"}`}>
          <div className="sticky top-20 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-display text-sm font-bold text-slate-900">Live 1-Page ATS PDF Preview</h2>
              {pdfUrl && (
                <a
                  href={pdfUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="text-xs font-semibold text-indigo-600 hover:underline inline-flex items-center gap-1"
                >
                  Open full tab <ExternalLink className="h-3 w-3" />
                </a>
              )}
            </div>
            {matchedKeywords.length > 0 && (
              <div className="mb-3 rounded-xl border border-emerald-200 bg-emerald-50/70 p-2.5">
                <div className="text-[11px] font-semibold text-emerald-900 mb-1.5">
                  JD Keywords Matched ({matchedKeywords.length})
                </div>
                <div className="flex flex-wrap gap-1">
                  {matchedKeywords.map((kw) => (
                    <span key={kw} className="rounded-md bg-white border border-emerald-200 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                      {kw}
                    </span>
                  ))}
                </div>
              </div>
            )}
            {pdfUrl ? (
              <iframe
                src={pdfUrl}
                title="Generated ATS Resume PDF"
                className="w-full h-[640px] rounded-xl border border-slate-200 bg-slate-50"
              />
            ) : (
              <div className="h-[520px] rounded-xl border border-dashed border-slate-300 bg-slate-50 flex flex-col items-center justify-center p-6 text-center">
                <FileText className="h-10 w-10 text-slate-300 mb-3" />
                <p className="text-sm font-semibold text-slate-700">Your tailored 1-page PDF appears here</p>
                <p className="text-xs text-slate-500 mt-1 max-w-xs">
                  Paste your GitHub, LinkedIn &amp; LeetCode links to auto-fill projects and skills, add mandatory Education, and click Generate.
                </p>
              </div>
            )}
          </div>
        </section>
      </main>
    </div>
  );
}
