import { useCallback, useEffect, useMemo, useState } from "react";
import "./App.css";
import UnitPage from "./unitpage";
import LearningAssistant from "./LearningAssistant";
import StudentTools from "./StudentTools";
import { API_BASE_URL } from "./apiConfig";
const CURRENT_YEAR = new Date().getFullYear();

const academicYears = [
  {
    year: "Year 1",
    semesters: [
      {
        name: "Semester 1",
        units: [
          "Foundations of Library and Information Science",
          "Principles of Knowledge Organization",
          "Information and Society",
          "Information Sources and Systems",
          "Fundamentals of Computer Systems",
          "Communication and Information Literacy Skills",
          "HIV/AIDS",
        ],
      },
      {
        name: "Semester 2",
        units: [
          "Collection Development",
          "Principles of Records Management",
          "Applied Organizational Psychology",
          "Information Technology Tools and Applications",
          "Mathematics for Social Sciences",
          "Development Studies and Social Ethics",
          "Academic and Professional Writing Skills",
        ],
      },
    ],
  },
  {
    year: "Year 2",
    semesters: [
      {
        name: "Semester 1",
        units: [
          "Information Processing and Organization I",
          "Information Searching and Retrieval",
          "Computer Communication Network Fundamentals",
          "Publishing and Book Trade",
          "Management of Information Organization",
          "Archives Administration",
          "Preservation and Conservation of Information Resources",
        ],
      },
      { name: "Semester 2", units: ["Units to be added"] },
    ],
  },
  {
    year: "Year 3",
    semesters: [
      { name: "Semester 1", units: ["Units to be added"] },
      { name: "Semester 2", units: ["Units to be added"] },
    ],
  },
  {
    year: "Year 4",
    semesters: [
      { name: "Semester 1", units: ["Units to be added"] },
      { name: "Semester 2", units: ["Units to be added"] },
    ],
  },
];

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, options);
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        `Cannot reach the Django API at ${API_BASE_URL || "the current site"}. Start the backend and retry; if it is running, check CORS settings.`,
        { cause: error }
      );
    }
    throw error;
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const validationMessages = Object.values(data)
      .flat()
      .filter((value) => typeof value === "string")
      .join(" ");
    throw new Error(
      data.detail || validationMessages || "Something went wrong. Please try again."
    );
  }
  return data;
}

const normalizeUnitName = (name = "") =>
  name
    .toLowerCase()
    .replace(/\borganisation\b/g, "organization")
    .replace(/\bi\b/g, "1")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

function AuthScreen({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    confirmPassword: "",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    if (mode === "register" && form.password !== form.confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      const endpoint = mode === "register" ? "register" : "login";
      const result = await request(`/api/auth/${endpoint}/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(
          mode === "register"
            ? {
                name: form.name,
                email: form.email,
                password: form.password,
                confirm_password: form.confirmPassword,
              }
            : { email: form.email, password: form.password }
        ),
      });
      onAuthenticated(result);
    } catch (submitError) {
      setError(
        submitError.message ||
          "Please check your details. Passwords must be at least 8 characters."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="auth-page">
      <section className="auth-card">
        <div className="auth-brand-mark">IS</div>
        <p className="eyebrow">INFORMATION SCIENCE LEARNING HUB</p>
        <h1>{mode === "login" ? "Welcome back" : "Create your account"}</h1>
        <p className="auth-intro">
          {mode === "login"
            ? "Sign in to pick up where you left off."
            : "Join your learning community and start tracking your progress."}
        </p>
        <div className="auth-tabs" role="tablist" aria-label="Account options">
          <button
            type="button"
            className={mode === "login" ? "selected" : ""}
            onClick={() => {
              setMode("login");
              setError("");
            }}
          >
            Sign in
          </button>
          <button
            type="button"
            className={mode === "register" ? "selected" : ""}
            onClick={() => {
              setMode("register");
              setError("");
            }}
          >
            Create account
          </button>
        </div>
        <form className="auth-form" onSubmit={handleSubmit}>
          {mode === "register" && (
            <label>
              Full name
              <input
                autoComplete="name"
                required
                value={form.name}
                onChange={(event) =>
                  setForm({ ...form, name: event.target.value })
                }
                placeholder="Faith Kamau"
              />
            </label>
          )}
          <label>
            Email address
            <input
              type="email"
              autoComplete="email"
              required
              value={form.email}
              onChange={(event) =>
                setForm({ ...form, email: event.target.value })
              }
              placeholder="you@example.com"
            />
          </label>
          <label>
            Password
            <input
              type="password"
              autoComplete={
                mode === "login" ? "current-password" : "new-password"
              }
              minLength={8}
              required
              value={form.password}
              onChange={(event) =>
                setForm({ ...form, password: event.target.value })
              }
              placeholder="At least 8 characters"
            />
          </label>
          {mode === "register" && (
            <label>
              Confirm password
              <input
                type="password"
                autoComplete="new-password"
                minLength={8}
                required
                value={form.confirmPassword}
                onChange={(event) =>
                  setForm({ ...form, confirmPassword: event.target.value })
                }
                placeholder="Re-enter your password"
              />
            </label>
          )}
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="primary-button auth-submit" disabled={submitting}>
            {submitting
              ? "Please wait..."
              : mode === "login"
                ? "Sign in"
                : "Create account"}
          </button>
        </form>
        <p className="auth-note">Your learning progress stays with your account.</p>
      </section>
    </main>
  );
}

function ProgressChart({ activity }) {
  const weeklyActivity = activity?.weekly_activity || [];
  const maxCount = Math.max(1, ...weeklyActivity.map((day) => day.count));
  const points = weeklyActivity
    .map((day, index) => {
      const x = 20 + index * 36;
      const y = 116 - (day.count / maxCount) * 84;
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <div className="activity-chart">
      <svg
        viewBox="0 0 256 148"
        role="img"
        aria-label="Learning activity over the last seven days"
      >
        {[32, 74, 116].map((y) => (
          <line key={y} x1="12" x2="244" y1={y} y2={y} className="chart-grid" />
        ))}
        {points && <polyline points={points} className="chart-line" />}
        {weeklyActivity.map((day, index) => {
          const x = 20 + index * 36;
          const y = 116 - (day.count / maxCount) * 84;
          return (
            <g key={day.date}>
              <circle cx={x} cy={y} r="4" className="chart-point">
                <title>
                  {`${day.count} ${day.count === 1 ? "activity" : "activities"} on ${day.date}`}
                </title>
              </circle>
              <text x={x} y="140" textAnchor="middle" className="chart-label">
                {new Date(`${day.date}T12:00:00`).toLocaleDateString("en", {
                  weekday: "short",
                })}
              </text>
            </g>
          );
        })}
      </svg>
      {!weeklyActivity.some((day) => day.count > 0) && (
        <p className="chart-empty">Your study activity will appear here.</p>
      )}
    </div>
  );
}

function AdminDashboard({ token, onBack }) {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    request("/api/admin/dashboard/", {
      headers: { Authorization: `Token ${token}` },
    })
      .then(setSummary)
      .catch((loadError) => setError(loadError.message));
  }, [token]);

  return (
    <section className="admin-dashboard">
      <div className="section-title-row">
        <div>
          <p className="eyebrow">ADMINISTRATION</p>
          <h1>Learning hub overview</h1>
          <p>Monitor student participation and manage learning content.</p>
        </div>
        <button className="secondary-button" onClick={onBack}>Student view</button>
      </div>
      {error && <p className="form-error" role="alert">{error}</p>}
      {!summary && !error ? (
        <p className="muted">Loading administration data...</p>
      ) : summary ? (
        <>
          <div className="stat-grid admin-stat-grid">
            {[
              ["Students", summary.students],
              ["Course units", summary.units],
              ["Learning resources", summary.resources],
              ["Activity this week", summary.activity_this_week],
              ["New contact messages", summary.new_contact_messages],
            ].map(([label, value]) => (
              <article className="stat-card" key={label}>
                <span>{label}</span>
                <strong>{value}</strong>
              </article>
            ))}
          </div>
          <section className="panel admin-activity">
            <h2>Recent student activity</h2>
            {summary.recent_activity.length ? (
              <div className="activity-list">
                {summary.recent_activity.map((item, index) => (
                  <article className="activity-row" key={`${item.created_at}-${index}`}>
                    <span className="activity-dot" />
                    <div>
                      <strong>{item.student}</strong>
                      <p>{item.activity_type} · {item.unit}</p>
                    </div>
                    <time>{new Date(item.created_at).toLocaleDateString()}</time>
                  </article>
                ))}
              </div>
            ) : (
              <p className="muted">No student activity has been recorded yet.</p>
            )}
          </section>
          <a className="admin-link" href={`${API_BASE_URL}/admin/`} target="_blank" rel="noreferrer">
            Open Django content administration
          </a>
        </>
      ) : null}
    </section>
  );
}

function App() {
  const [auth, setAuth] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("learning-hub-auth") || "null");
    } catch {
      return null;
    }
  });
  const [checkingAuth, setCheckingAuth] = useState(Boolean(auth?.token));
  const [units, setUnits] = useState([]);
  const [activity, setActivity] = useState(null);
  const [profile, setProfile] = useState(null);
  const [selectedUnit, setSelectedUnit] = useState("");
  const [openYear, setOpenYear] = useState("Year 1");
  const [activeView, setActiveView] = useState("Dashboard");
  const [pageError, setPageError] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchFocused, setSearchFocused] = useState(false);
  const [searchUnits, setSearchUnits] = useState([]);
  const [unitSearchQuery, setUnitSearchQuery] = useState("");
  const [searchResources, setSearchResources] = useState([]);
  const [resourceSearchQuery, setResourceSearchQuery] = useState("");
  const [searchError, setSearchError] = useState("");
  const [unitSearchError, setUnitSearchError] = useState("");
  const [footerModal, setFooterModal] = useState("");

  const token = auth?.token;
  const user = auth?.user;
  const greetingName = user?.name || "Faith";

  const saveAuth = useCallback((result) => {
    localStorage.setItem("learning-hub-auth", JSON.stringify(result));
    setAuth(result);
  }, []);

  const clearAuth = useCallback(() => {
    localStorage.removeItem("learning-hub-auth");
    setAuth(null);
    setProfile(null);
    setActivity(null);
    setUnits([]);
    setSelectedUnit("");
  }, []);

  const signOut = useCallback(async () => {
    try {
      if (token) {
        await request("/api/auth/logout/", {
          method: "POST",
          headers: { Authorization: `Token ${token}` },
        });
      }
    } catch (error) {
      console.error("Could not revoke the sign-in token:", error);
    } finally {
      clearAuth();
    }
  }, [token, clearAuth]);

  useEffect(() => {
    if (!token) return;
    request("/api/auth/me/", {
      headers: { Authorization: `Token ${token}` },
    })
      .then((currentUser) => {
        const renewedAuth = { token, user: currentUser };
        localStorage.setItem("learning-hub-auth", JSON.stringify(renewedAuth));
        setAuth(renewedAuth);
      })
      .catch(clearAuth)
      .finally(() => setCheckingAuth(false));
  }, [token, clearAuth]);

  useEffect(() => {
    if (!token) return undefined;
    let active = true;
    request("/api/profile/", {
      headers: { Authorization: `Token ${token}` },
    })
      .then((profileData) => {
        if (active) setProfile(profileData);
      })
      .catch((error) => {
        if (active) setPageError(`Profile settings could not be loaded: ${error.message}`);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const updateProfile = useCallback(
    (profileData) => {
      setProfile(profileData);
      let currentAuth;
      try {
        currentAuth = JSON.parse(localStorage.getItem("learning-hub-auth") || "null");
      } catch {
        return;
      }
      if (!currentAuth?.token || !currentAuth.user) return;
      const updatedAuth = {
        token: currentAuth.token,
        user: {
          ...currentAuth.user,
          name: profileData.name || currentAuth.user.name,
          email: profileData.email || currentAuth.user.email,
        },
      };
      localStorage.setItem("learning-hub-auth", JSON.stringify(updatedAuth));
      setAuth(updatedAuth);
    },
    []
  );

  const loadStudentData = useCallback(
    () =>
      Promise.all([
        request("/api/units/"),
        request("/api/activity/summary/", {
          headers: { Authorization: `Token ${token}` },
        }),
      ]),
    [token]
  );

  const refreshStudentData = useCallback(async () => {
    const [unitData, activityData] = await loadStudentData();
    setUnits(unitData);
    setActivity(activityData);
  }, [loadStudentData]);

  useEffect(() => {
    if (!token || user?.is_staff) return;
    let active = true;
    loadStudentData()
      .then(([unitData, activityData]) => {
        if (active) {
          setUnits(unitData);
          setActivity(activityData);
        }
      })
      .catch((error) => {
        if (active) setPageError(error.message);
      });
    return () => {
      active = false;
    };
  }, [token, user?.is_staff, loadStudentData]);

  useEffect(() => {
    const query = searchQuery.trim();
    if (query.length < 2) return undefined;
    let active = true;
    const timeout = window.setTimeout(() => {
      request(`/api/units/?search=${encodeURIComponent(query)}`)
        .then((results) => {
          if (active) {
            setSearchUnits(results);
            setUnitSearchQuery(query.toLowerCase());
            setUnitSearchError("");
          }
        })
        .catch((error) => {
          if (active) setUnitSearchError(`Course search failed: ${error.message}`);
        });
      request(`/api/learning-resources/?search=${encodeURIComponent(query)}`)
        .then((results) => {
          if (active) {
            setSearchResources(results);
            setResourceSearchQuery(query.toLowerCase());
            setSearchError("");
          }
        })
        .catch((error) => {
          if (active) setSearchError(`Search could not be completed: ${error.message}`);
        });
    }, 180);
    return () => {
      active = false;
      window.clearTimeout(timeout);
    };
  }, [searchQuery]);

  const logActivity = useCallback(
    async (activityType, unitId) => {
      try {
        await request("/api/activity/", {
          method: "POST",
          headers: {
            Authorization: `Token ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            activity_type: activityType,
            ...(unitId ? { unit: unitId } : {}),
          }),
        });
        const [unitData, activityData] = await loadStudentData();
        setUnits(unitData);
        setActivity(activityData);
        setPageError("");
      } catch (error) {
        setPageError(`Activity could not be saved: ${error.message}`);
      }
    },
    [token, loadStudentData]
  );

  const completedUnitIds = useMemo(
    () => new Set(activity?.completed_unit_ids || []),
    [activity]
  );
  const completed = activity?.completed_units || 0;
  const totalUnits = activity?.total_units || 0;
  const completionPercent = totalUnits
    ? Math.min(100, Math.round((completed / totalUnits) * 100))
    : 0;
  const normalizedSearch = searchQuery.trim().toLowerCase();
  const searchableUnits = useMemo(() => {
    const results = new Map();
    academicYears.forEach((year) => {
      year.semesters.forEach((semester) => {
        semester.units.forEach((name) => {
          if (name !== "Units to be added") {
            results.set(name.toLowerCase(), { name, year: year.year, semester: semester.name });
          }
        });
      });
    });
    units.forEach((unit) => {
      results.set(unit.name.toLowerCase(), {
        ...results.get(unit.name.toLowerCase()),
        ...unit,
      });
    });
    return Array.from(results.values());
  }, [units]);
  const unitSearchMap = new Map(
    [...searchableUnits, ...searchUnits].map((unit) => [unit.name.toLowerCase(), unit])
  );
  const matchingSearchUnits = normalizedSearch
    ? Array.from(unitSearchMap.values())
        .filter((unit) =>
          `${unit.name} ${unit.code || ""}`.toLowerCase().includes(normalizedSearch)
        )
        .slice(0, 5)
    : [];
  const matchingSearchResources =
    resourceSearchQuery === normalizedSearch
      ? searchResources
          .filter((resource) =>
            `${resource.title} ${resource.description || ""} ${resource.unit_name || ""} ${resource.resource_type || ""}`
              .toLowerCase()
              .includes(normalizedSearch)
          )
          .slice(0, 5)
      : [];
  const matchingYears = academicYears
    .map((year) => ({
      ...year,
      semesters: year.semesters
        .map((semester) => ({
          ...semester,
          units: semester.units.filter(
            (unit) => {
              if (!normalizedSearch) return true;
              const record = units.find(
                (item) => item.name.trim().toLowerCase() === unit.trim().toLowerCase()
              );
              return `${unit} ${record?.code || ""}`.toLowerCase().includes(normalizedSearch);
            }
          ),
        }))
        .filter((semester) => semester.units.length > 0),
    }))
    .filter((year) => year.semesters.length > 0);
  const nextUnitToComplete = units.find(
    (unit) => !completedUnitIds.has(unit.id)
  );

  if (checkingAuth) {
    return <main className="loading-screen">Loading your learning hub...</main>;
  }
  if (!auth?.token || !user) {
    return <AuthScreen onAuthenticated={saveAuth} />;
  }

  if (selectedUnit) {
    const unitRecord = units.find(
      (unit) => normalizeUnitName(unit.name) === normalizeUnitName(selectedUnit)
    );
    return (
      <UnitPage
        token={token}
        unitName={unitRecord?.name || selectedUnit}
        unitId={unitRecord?.id}
        isCompleted={completedUnitIds.has(unitRecord?.id)}
        onComplete={() => logActivity("unit_completed", unitRecord?.id)}
        onResourceOpen={() => logActivity("resource_opened", unitRecord?.id)}
        onQuizCompleted={refreshStudentData}
        onBack={() => setSelectedUnit("")}
      />
    );
  }

  const handleOpenUnit = (name) => {
    if (name === "Units to be added") return;
    const unitRecord = units.find(
      (unit) => normalizeUnitName(unit.name) === normalizeUnitName(name)
    );
    setSelectedUnit(unitRecord?.name || name);
    logActivity("unit_opened", unitRecord?.id);
  };

  const openSearchUnit = (name) => {
    setActiveView("Dashboard");
    setSearchFocused(false);
    setSearchQuery("");
    setSearchError("");
    handleOpenUnit(name);
  };

  const handleSearchSubmit = (event) => {
    event.preventDefault();
    if (matchingSearchUnits.length) {
      openSearchUnit(matchingSearchUnits[0].name);
    } else if (matchingSearchResources.length) {
      openSearchUnit(matchingSearchResources[0].unit_name);
    }
  };

  const openHelp = () => {
    setActiveView("Contact");
    document.getElementById("dashboard-top")?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <div
      className="app"
      data-theme={profile?.appearance || "light"}
      data-accent={profile?.theme || "purple"}
      data-font-size={profile?.font_size || "medium"}
      data-contrast={profile?.high_contrast ? "high" : "normal"}
      data-reading={profile?.reading_preference || "standard"}
    >
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">🎓</div>
          <h2>Information Science<br />Learning Hub</h2>
          <p>Learn • Revise • Excel</p>
        </div>
        <nav aria-label="Main navigation">
          {[
            ["🏠", "Dashboard"],
            ["📚", "Courses"],
            ["▦", "Study Planner"],
            ["🗂", "Flashcards"],
            ["🔖", "Bookmarks"],
            ["📈", "Progress"],
            ["📁", "Resources"],
            ["👤", "My Profile"],
            ["⚙️", "Settings"],
            ["ⓘ", "About"],
            ["✉", "Contact"],
            ...(user.is_staff ? [["⚙", "Administration"]] : []),
          ].map(([icon, name]) => (
            <button
              className={activeView === name ? "menu-item active" : "menu-item"}
              key={name}
              onClick={() => {
                setActiveView(name);
                const target =
                  name === "Courses" ? "academic" :
                  name === "Dashboard" ? "dashboard-top" : "";
                if (target) {
                  document.getElementById(target)?.scrollIntoView({ behavior: "smooth" });
                }
              }}
            >
              <span>{icon}</span>{name}
            </button>
          ))}
        </nav>
        <div className="motivation">
          <div>🏆</div>
          <h3>Aim for First Class!</h3>
          <p>You can do it! 💪</p>
        </div>
      </aside>

      <main className="main" id="dashboard-top">
        <header className="topbar">
          <form
            className="dashboard-search"
            role="search"
            onSubmit={handleSearchSubmit}
            onBlur={(event) => {
              if (!event.currentTarget.contains(event.relatedTarget)) {
                setSearchFocused(false);
              }
            }}
          >
            <input
              type="search"
              placeholder="Search courses and resources..."
              aria-label="Search courses and resources"
              aria-expanded={searchFocused && Boolean(normalizedSearch)}
              aria-controls="dashboard-search-results"
              value={searchQuery}
              onFocus={() => setSearchFocused(true)}
              onChange={(event) => {
                setSearchQuery(event.target.value);
                setSearchFocused(true);
                setSearchError("");
                setUnitSearchError("");
              }}
              onKeyDown={(event) => {
                if (event.key === "Escape") setSearchFocused(false);
              }}
            />
            <button type="submit" className="search-submit" aria-label="Search">
              <svg viewBox="0 0 20 20" aria-hidden="true">
                <circle cx="8.5" cy="8.5" r="5.5" />
                <path d="m12.5 12.5 4 4" />
              </svg>
            </button>
            {searchQuery && (
              <button
                type="button"
                className="search-clear"
                aria-label="Clear search"
                onClick={() => {
                  setSearchQuery("");
                  setSearchError("");
                  setSearchFocused(false);
                }}
              >
                ×
              </button>
            )}
            {searchFocused && normalizedSearch && (
              <div
                className="search-results"
                id="dashboard-search-results"
                role="listbox"
                aria-label="Search results"
              >
                <p className="search-result-heading">Course units</p>
                {matchingSearchUnits.length ? matchingSearchUnits.map((unit) => (
                  <button
                    type="button"
                    role="option"
                    aria-selected="false"
                    className="search-result"
                    key={`unit-${unit.id || unit.name}`}
                    onClick={() => openSearchUnit(unit.name)}
                  >
                    <span className="search-result-icon">📚</span>
                    <span><strong>{unit.name}</strong><small>{unit.code || unit.year || "Course unit"}</small></span>
                  </button>
                )) : unitSearchError ? (
                  <p className="search-error" role="alert">{unitSearchError}</p>
                ) : unitSearchQuery !== normalizedSearch ? (
                  <p className="search-empty">Searching course units...</p>
                ) : (
                  <p className="search-empty">No course units match that search.</p>
                )}

                {normalizedSearch.length >= 2 && (
                  <>
                    <p className="search-result-heading">Learning resources</p>
                    {matchingSearchResources.map((resource) => (
                      <button
                        type="button"
                        role="option"
                        aria-selected="false"
                        className="search-result"
                        key={`resource-${resource.id}`}
                        onClick={() => openSearchUnit(resource.unit_name)}
                      >
                        <span className="search-result-icon">📄</span>
                        <span><strong>{resource.title}</strong><small>{resource.unit_name} · {resource.resource_type.replaceAll("_", " ")}</small></span>
                      </button>
                    ))}
                    {searchError && <p className="search-error" role="alert">{searchError}</p>}
                    {!searchError && resourceSearchQuery !== normalizedSearch && (
                      <p className="search-empty">Searching learning resources...</p>
                    )}
                    {!searchError && resourceSearchQuery === normalizedSearch && !matchingSearchResources.length && (
                      <p className="search-empty">No learning resources match that search.</p>
                    )}
                  </>
                )}
              </div>
            )}
          </form>
          <div className="profile">
            <span className="notification" aria-hidden="true">🔔</span>
            <div className="avatar" aria-hidden="true">
              {profile?.profile_picture ? (
                <img className="avatar-photo" src={profile.profile_picture} alt="" />
              ) : greetingName.slice(0, 1).toUpperCase()}
            </div>
            <div><strong>{greetingName}</strong><small>{user.is_staff ? "Administrator" : "JKUAT"}</small></div>
            <button className="sign-out-button" onClick={signOut}>Sign out</button>
          </div>
        </header>

        {user.is_staff && activeView === "Administration" ? (
          <div className="admin-dashboard">
            <AdminDashboard token={token} onBack={() => setActiveView("Dashboard")} />
          </div>
        ) : [
          "Study Planner",
          "Flashcards",
          "Bookmarks",
          "Progress",
          "Resources",
          "About",
          "Contact",
          "My Profile",
          "Settings",
        ].includes(activeView) ? (
          <>
            {pageError && <p className="form-error" role="alert">{pageError}</p>}
            <StudentTools
              view={activeView}
              token={token}
              userId={user.id}
              units={units}
              user={user}
              onSignOut={signOut}
              onProfileChange={updateProfile}
            />
          </>
        ) : (
          <>
            {pageError && <p className="form-error" role="alert">{pageError}</p>}
            <section className="hero">
              <div className="hero-text">
                  <p className="eyebrow">YOUR PERSONAL LEARNING SPACE</p>
                  <h1>Welcome back,<br />
                    <span>{greetingName}!</span>
                </h1>
                  <p>Learn smarter, revisit your courses, and keep moving towards your goals.</p>
                <button                 onClick={() => document.getElementById("academic")?.scrollIntoView({ behavior: "smooth" })}>
                  Explore Courses →
                </button>
              </div>
              <div className="hero-image" />
            </section>

            <section className="quick-access" id="quick-access">
              <div className="section-heading">
                <div>
                  <h2>Quick Access</h2>
                  <p>Everything you need for your learning journey.</p>
                </div>
              </div>
              <div className="quick-access-grid">
                <div className="quick-card">
                  <div className="quick-icon">📚</div>
                  <h3>My Courses</h3>
                  <p>Explore your academic years, semesters and units.</p>
                  <button onClick={() => document.getElementById("academic")?.scrollIntoView({ behavior: "smooth" })}>
                    Explore Courses →
                  </button>
                </div>
                <div className="quick-card">
                  <div className="quick-icon">📝</div>
                  <h3>Unit Quizzes</h3>
                  <p>Choose a course unit, then answer its multiple-choice questions.</p>
                  <button onClick={() => document.getElementById("academic")?.scrollIntoView({ behavior: "smooth" })}>
                    Choose a unit →
                  </button>
                </div>
                <div className="quick-card">
                  <div className="quick-icon">📅</div>
                  <h3>Study Planner</h3>
                  <p>Organise your study sessions and learning goals.</p>
                  <button onClick={() => setActiveView("Study Planner")}>Open planner →</button>
                </div>
                <div className="quick-card">
                  <div className="quick-icon">📖</div>
                  <h3>Resources</h3>
                  <p>Access notes, slides and revision materials.</p>
                  <button onClick={() => setActiveView("Resources")}>Browse resources →</button>
                </div>
              </div>
            </section>

            <div className="content-grid">
              <section className="academic" id="academic">
                <h2>🎓 Academic Structure</h2>
                {matchingYears.length ? matchingYears.map((year) => (
                  <div className="year-card" key={year.year}>
                    <button
                      className="year-heading"
                      aria-expanded={openYear === year.year}
                      onClick={() => setOpenYear(openYear === year.year ? "" : year.year)}
                    >
                      <span>🎓</span>
                      <strong>{year.year}</strong>
                      <span className="arrow">{openYear === year.year ? "⌃" : "⌄"}</span>
                    </button>
                    {openYear === year.year && (
                      <div className="semester-grid">
                        {year.semesters.map((semester) => (
                          <div className="semester" key={semester.name}>
                            <h3>{semester.name}</h3>
                            <ul>
                              {semester.units.map((unit) => {
                                const djangoUnit = units.find(
                                  (item) => normalizeUnitName(item.name) === normalizeUnitName(unit)
                                );
                                return (
                                  <li key={unit}>
                                    <button
                                      disabled={unit === "Units to be added"}
                                      onClick={() => handleOpenUnit(unit)}
                                    >
                                      {unit}
                                      {djangoUnit && <span className="unit-code"> ({djangoUnit.code})</span>}
                                    </button>
                                  </li>
                                );
                              })}
                            </ul>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )) : <p>No courses match “{searchQuery}”.</p>}
              </section>

              <aside className="right-column">
                <section className="progress-card" id="progress">
                  <h2>📊 My Progress</h2>
                  <div
                    className="progress-circle"
                    style={{ "--progress": `${completionPercent}%` }}
                    role="img"
                    aria-label={`${completionPercent}% of available course units completed`}
                  >
                    <span>{completionPercent}%</span>
                  </div>
                  <h3>Overall Progress</h3>
                  <p>Great work! ⭐</p>
                  <hr />
                  <p>✅ Completed Units <strong>{completed} / {totalUnits}</strong></p>
                  <button
                    onClick={() => nextUnitToComplete && logActivity("unit_completed", nextUnitToComplete.id)}
                    disabled={!nextUnitToComplete}
                  >
                    Mark a Unit as Completed
                  </button>
                  <hr />
                  <h3>Learning Activity · Last 7 Days</h3>
                  <ProgressChart activity={activity} />
                  <button
                    className="progress-detail-link"
                    onClick={() => setActiveView("Progress")}
                  >
                    View detailed progress →
                  </button>
                </section>

                <div id="assistant">
                  <LearningAssistant />
                </div>

                <section className="tasks-card">
                  <h3>📅 Upcoming Tasks</h3>
                  <p>Plan your next study session and keep your deadlines in one place.</p>
                  <button className="tool-link-button" onClick={() => setActiveView("Study Planner")}>
                    Open Study Planner →
                  </button>
                </section>

                <section className="encourage-card">
                  <h3>🏆 Keep Going!</h3>
                  <p>You are doing great in your studies.</p>
                  <button onClick={() => document.getElementById("academic")?.scrollIntoView({ behavior: "smooth" })}>
                    Continue Learning →
                  </button>
                </section>
              </aside>
            </div>
          </>
        )}
      </main>
      <footer className="footer">
        <span>📖 Information Science Learning Hub | JKUAT</span>
        <nav className="footer-policy-links" aria-label="Footer links">
          <button type="button" onClick={() => setFooterModal("privacy")}>Privacy Policy</button>
          <span aria-hidden="true">|</span>
          <button type="button" onClick={() => setFooterModal("terms")}>Terms of Use</button>
          <span aria-hidden="true">|</span>
          <button type="button" onClick={openHelp}>Help</button>
        </nav>
        <span className="footer-copyright">
          © {CURRENT_YEAR} Information Science Learning Hub
          <small>Created by Faith Cheptoo</small>
        </span>
      </footer>
      {footerModal && (
        <div
          className="footer-modal-backdrop"
          onClick={(event) => {
            if (event.target === event.currentTarget) setFooterModal("");
          }}
        >
          <section
            className="footer-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="footer-modal-title"
          >
            <button
              className="footer-modal-close"
              type="button"
              aria-label="Close"
              onClick={() => setFooterModal("")}
            >
              ×
            </button>
            <h2 id="footer-modal-title">
              {footerModal === "privacy" ? "Privacy Policy" : "Terms of Use"}
            </h2>
            {footerModal === "privacy" ? (
              <>
                <p>Your profile, preferences, planner tasks, bookmarks, flashcards, and study activity are stored to provide your learning tools.</p>
                <p>Authorized administrators can review learning activity and contact messages to support the hub. Keep your password private and sign out when using a shared device.</p>
                <p>For questions about your account information, contact the learning hub team using Help.</p>
              </>
            ) : (
              <>
                <p>Use the Learning Hub for personal study and follow the academic and copyright rules that apply to your course materials.</p>
                <p>Keep your account secure and only upload profile images or learning content that you have permission to use.</p>
                <p>The hub supports your learning; confirm course requirements and assessment instructions with your instructors.</p>
              </>
            )}
            <button className="primary-button" type="button" onClick={() => setFooterModal("")}>Close</button>
          </section>
        </div>
      )}
    </div>
  );
}

export default App;
