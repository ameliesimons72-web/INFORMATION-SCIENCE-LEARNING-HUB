import { useState, useEffect } from "react";
import "./Unitpage.css";
import LearningAssistant from "./LearningAssistant";
import { UnitQuiz } from "./StudentTools";
import { API_BASE_URL } from "./apiConfig";
const RESOURCE_SECTIONS = {
  "Lecture Notes": {
    type: "notes",
    label: "notes",
    icon: "📄",
    action: "Open / Download Notes",
  },
  "Study Slides": {
    type: "slides",
    label: "slides",
    icon: "📊",
    action: "Open / Download Slides",
  },
  "Question Papers": {
    type: "papers",
    label: "question papers",
    icon: "📝",
    action: "Open / Download Paper",
  },
  "Practice Questions": {
    type: "practice_questions",
    label: "practice questions",
    icon: "✍️",
    action: "Open / Download Questions",
  },
  Quizzes: {
    type: "quizzes",
    label: "quizzes",
    icon: "🎯",
    action: "Open / Download Quiz",
  },
  References: {
    type: "references",
    label: "references",
    icon: "📖",
    action: "Open / Download Reference",
  },
};

const INLINE_HTML_RESOURCE_TYPES = new Set([
  "slides",
  "practice_questions",
  "quizzes",
  "references",
]);

const learningResources = [
  {
    icon: "📚",
    title: "Lecture Notes",
    description: "Read and study your approved course notes.",
    label: "Study materials",
  },
  {
    icon: "📊",
    title: "Study Slides",
    description: "Learn through organised visual presentations.",
    label: "Visual learning",
  },
  {
    icon: "📝",
    title: "Question Papers",
    description: "Practise with previous examination papers.",
    label: "Exam preparation",
  },
  {
    icon: "✍️",
    title: "Practice Questions",
    description: "Strengthen your understanding of each topic.",
    label: "Revision",
  },
  {
    icon: "🎯",
    title: "Quizzes",
    description: "Test your knowledge and check your answers.",
    label: "Self assessment",
  },
  {
    icon: "📖",
    title: "References",
    description: "Explore books and recommended resources.",
    label: "Further reading",
  },
];

function UnitPage({
  unitName,
  unitId,
  token,
  isCompleted,
  onComplete,
  onResourceOpen,
  onQuizCompleted,
  onBack,
}) {
  const [activeSection, setActiveSection] = useState("");
  const [resources, setResources] = useState([]);
  const [loadingResources, setLoadingResources] = useState(false);
  const [resourcesError, setResourcesError] = useState("");
  const [resourcesRetry, setResourcesRetry] = useState(0);
  const [openPreviewId, setOpenPreviewId] = useState(null);
  const [resourcePreviews, setResourcePreviews] = useState({});
  const resourceSection = RESOURCE_SECTIONS[activeSection];
  const resourceType = resourceSection?.type || "";

  const loadResourcePreview = async (resource) => {
    setResourcePreviews((previews) => ({
      ...previews,
      [resource.id]: { loading: true },
    }));

    try {
      const response = await fetch(
        new URL(resource.file, API_BASE_URL || window.location.origin)
      );
      if (!response.ok) {
        throw new Error("Could not load this resource.");
      }

      const { default: mammoth } = await import("mammoth/mammoth.browser");
      const { value } = await mammoth.extractRawText({
        arrayBuffer: await response.arrayBuffer(),
      });
      setResourcePreviews((previews) => ({
        ...previews,
        [resource.id]: { text: value },
      }));
    } catch (error) {
      console.error("Error previewing learning resource:", error);
      setResourcePreviews((previews) => ({
        ...previews,
        [resource.id]: {
          error: "Preview couldn't be loaded. Please try again or download the file.",
        },
      }));
    }
  };

  const toggleResourcePreview = (resource, isPdf) => {
    if (openPreviewId === resource.id) {
      setOpenPreviewId(null);
      return;
    }

    setOpenPreviewId(resource.id);
    if (!isPdf && !resourcePreviews[resource.id]) {
      loadResourcePreview(resource);
    }
  };

  useEffect(() => {
    if (!resourceType || resourceType === "quizzes") {
      return;
    }

    const controller = new AbortController();

    const fetchResources = async () => {
      setLoadingResources(true);
      setResourcesError("");

      try {
        const unitFilter = unitId
          ? `unit_id=${encodeURIComponent(unitId)}`
          : `unit_name=${encodeURIComponent(unitName)}`;
        const response = await fetch(
          `${API_BASE_URL}/api/learning-resources/?${unitFilter}&resource_type=${resourceType}`,
          { signal: controller.signal }
        );

        if (!response.ok) {
          throw new Error(`Could not load ${activeSection.toLowerCase()}.`);
        }

        const data = await response.json();
        setResources(data);
      } catch (error) {
        if (error.name !== "AbortError") {
          console.error(`Error fetching ${activeSection.toLowerCase()}:`, error);
          setResourcesError(
            `${activeSection} couldn't be loaded. Check your connection and try again.`
          );
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoadingResources(false);
        }
      }
    };

    fetchResources();
    return () => controller.abort();
  }, [activeSection, resourceType, unitId, unitName, resourcesRetry]);

  if (resourceType === "quizzes") {
    return (
      <div className="unit-page">
        <button className="back-button" onClick={() => setActiveSection("")}>
          ← Back to Unit
        </button>
        <UnitQuiz
          token={token}
          unitId={unitId}
          unitName={unitName}
          onQuizCompleted={onQuizCompleted}
        />
      </div>
    );
  }

  if (resourceType) {
    const isSlidesSection = resourceType === "slides";
    const resourceLabel = resourceSection.label;

    return (
      <div className="unit-page">
        <button
          className="back-button"
          onClick={() => setActiveSection("")}
        >
          ← Back to Unit
        </button>

        {!INLINE_HTML_RESOURCE_TYPES.has(resourceType) && (
          <div className="unit-header">
            <span className="unit-label">STUDY MATERIALS</span>
            <h1>{activeSection}</h1>
            <p>{unitName}</p>
          </div>
        )}

        <div className="resource-browser">
          {resourceType !== "quizzes" &&
            !INLINE_HTML_RESOURCE_TYPES.has(resourceType) && (
            <div className="resource-heading">
              <h2>Available materials</h2>
              <p>Uploaded {resourceLabel} for this unit.</p>
            </div>
          )}

          {loadingResources ? (
            <p className="resource-status" role="status">
              Loading {resourceLabel}...
            </p>
          ) : resourcesError ? (
            <div className="resources-empty" role="alert">
              <p>{resourcesError}</p>
              <button
                className="resource-retry"
                onClick={() => setResourcesRetry((retry) => retry + 1)}
              >
                Try again
              </button>
            </div>
          ) : resources.length > 0 ? (
            <div className="resource-list">
              {resources.map((resource) => {
                const resourceUrl = new URL(
                  resource.file,
                  API_BASE_URL || window.location.origin
                );
                const extension = resourceUrl.pathname.toLowerCase();
                const isPdf = extension.endsWith(".pdf");
                const isWordDocument = extension.endsWith(".docx");
                const isHtmlDocument = extension.endsWith(".html");
                const inlineResourceUrl = import.meta.env.DEV
                  ? `${resourceUrl.pathname}${resourceUrl.search}${resourceUrl.hash}`
                  : resourceUrl.href;
                const showInlineResource =
                  INLINE_HTML_RESOURCE_TYPES.has(resourceType) && isHtmlDocument;
                const preview = resourcePreviews[resource.id];

                if (showInlineResource) {
                  return (
                    <article
                      className="resource-card resource-card-inline"
                      key={resource.id}
                    >
                      <div className="resource-preview resource-inline-preview">
                        <iframe
                          title={`${activeSection}: ${resource.title}`}
                          src={inlineResourceUrl}
                          sandbox=""
                        />
                      </div>
                    </article>
                  );
                }

                return (
                  <article className="resource-card" key={resource.id}>
                    <span className="resource-file-icon" aria-hidden="true">
                      {resourceSection.icon}
                    </span>
                    <div className="resource-details">
                      <h3>{resource.title}</h3>
                      {resource.description && <p>{resource.description}</p>}
                    </div>
                    <div className="resource-actions">
                      {!isSlidesSection && (isPdf || isWordDocument) && (
                        <button
                          className="resource-preview-button"
                          onClick={() => toggleResourcePreview(resource, isPdf)}
                        >
                          {openPreviewId === resource.id ? "Hide Preview" : "Read Online"}
                        </button>
                      )}
                      <a
                        className="resource-file-link"
                        href={resourceUrl.href}
                        target="_blank"
                        rel="noreferrer"
                        onClick={onResourceOpen}
                      >
                        {resourceSection.action}
                      </a>
                    </div>

                    {!isSlidesSection && openPreviewId === resource.id && (
                      <div className="resource-preview">
                        {isPdf ? (
                          <iframe
                            title={`Preview: ${resource.title}`}
                            src={resourceUrl.href}
                          />
                        ) : preview?.loading ? (
                          <p role="status">Preparing note preview...</p>
                        ) : preview?.error ? (
                          <div role="alert">
                            <p>{preview.error}</p>
                            <button
                              className="resource-retry"
                              onClick={() => loadResourcePreview(resource)}
                            >
                              Try again
                            </button>
                          </div>
                        ) : preview?.text ? (
                          <pre>{preview.text}</pre>
                        ) : (
                          <p>This document contains no readable text.</p>
                        )}
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          ) : (
            <div className="resources-empty">
              <span aria-hidden="true">{resourceSection.icon}</span>
              <h3>No {resourceLabel} uploaded yet</h3>
              <p>Uploaded {resourceLabel} for this unit will appear here.</p>
            </div>
          )}

          {(resourceType === "quizzes" || resourceType === "practice_questions") && (
            <button
              className="back-button resource-return-button"
              onClick={() => setActiveSection("")}
            >
              ← Back to Unit
            </button>
          )}
        </div>
      </div>
    );
  }

  if (activeSection) {
    return (
      <div className="unit-page">
        <button
          className="back-button"
          onClick={() => setActiveSection("")}
        >
          ← Back to Unit
        </button>

        <div className="unit-header">
          <span className="unit-label">UNIT LEARNING SPACE</span>
          <h1>{activeSection}</h1>
          <p>{unitName}</p>
        </div>

        <div className="empty-notes">
          <span>🚧</span>
          <h3>{activeSection} is being developed</h3>
          <p>
            This learning section will be available
            as we build the platform.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="unit-page">
      <button onClick={onBack} className="back-button">
        ← Back to Dashboard
      </button>

      <div className="unit-header">
        <span className="unit-label">
          INFORMATION SCIENCE LEARNING HUB
        </span>

        <h1>{unitName}</h1>

        <p>
          Welcome to your learning space.
          Everything you need to study, practise and improve
          is organised here.
        </p>

        <div className="unit-meta">
          <span>🎓 Student Learning Space</span>
          <span>📚 Course Resources</span>
        </div>
      </div>

      <div className="learning-heading">
        <div>
          <h2>Your Learning Resources</h2>
          <p>Choose a section to explore your study materials.</p>
        </div>
      </div>

      <div className="learning-sections">
        {learningResources.map((resource) => (
          <button
            className="learning-card"
            key={resource.title}
            onClick={() => setActiveSection(resource.title)}
          >
            <span className="resource-icon">
              {resource.icon}
            </span>

            <span className="resource-label">
              {resource.label}
            </span>

            <h2>{resource.title}</h2>

            <p>{resource.description}</p>

            <span className="resource-link">
              Explore section →
            </span>
          </button>
        ))}
      </div>

      {unitId && (
        <div className="unit-completion">
          {isCompleted ? (
            <span className="unit-completed-label">Unit completed</span>
          ) : (
            <button className="unit-complete-button" onClick={onComplete}>
              Mark this unit complete
            </button>
          )}
        </div>
      )}

      <LearningAssistant unitName={unitName} />
    </div>
  );
}

export default UnitPage;