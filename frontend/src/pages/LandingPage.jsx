import { useNavigate } from "react-router-dom";

function LandingPage() {
  const navigate = useNavigate();

  const handleStart = () => {
    navigate("/documents");
  };

  return (
    <main className="landing-page">
      <nav className="landing-nav">
        <button
          type="button"
          className="brand"
          onClick={() => navigate("/")}
        >
          Academic Document <span>Intelligence</span>
        </button>

        <div className="nav-links">
          <a href="#features">Features</a>
          <a href="#how-it-works">How it works</a>
          <button
            type="button"
            className="nav-text-link"
            onClick={() => navigate("/pyq")}
          >
            PYQ Analysis
          </button>
        </div>

        <button type="button" className="btn btn-primary" onClick={handleStart}>
          Open workspace
        </button>
      </nav>

      <section className="hero">
        <div className="hero-content">
          <p className="eyebrow">Academic document intelligence</p>
          <h1>
            Study from your PDFs.
            <br />
            <span>Ask with confidence.</span>
          </h1>
          <p className="hero-description">
            Upload course material, ask follow-up questions with saved chat
            history, generate quizzes and notes, and analyze previous-year
            papers in one workspace.
          </p>
          <button type="button" className="btn btn-primary" onClick={handleStart}>
            Get started
          </button>
        </div>

        <div className="hero-visual" aria-hidden="true">
          <div className="preview-card">
            <div className="preview-header">
              <div className="preview-badge">PDF</div>
              <div>
                <p>Database_Systems.pdf</p>
                <small>Processed · ready for chat</small>
              </div>
            </div>
            <div className="preview-chat">
              <div className="preview-user">What is normalization?</div>
              <div className="preview-ai">
                Normalization organizes tables to reduce redundancy and improve
                data integrity.
              </div>
              <div className="preview-user">Explain its types.</div>
              <div className="preview-ai">
                Common forms include 1NF, 2NF, 3NF, and BCNF...
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="features" className="landing-section">
        <div className="section-intro">
          <p className="eyebrow">Why it helps</p>
          <h2>
            Built for study workflows,
            <br />
            <span>not generic chat demos.</span>
          </h2>
          <p>
            Clear answers grounded in your documents, with conversation memory
            and practical academic tools.
          </p>
        </div>

        <div className="features-grid">
          <article className="feature-card">
            <div className="feature-number">01</div>
            <h3>Context-aware chat</h3>
            <p>
              Follow-up questions stay in the same conversation, with sources
              linked back to pages in your PDF.
            </p>
          </article>
          <article className="feature-card">
            <div className="feature-number">02</div>
            <h3>Quizzes and notes</h3>
            <p>
              Generate practice questions and study notes from the same uploaded
              material.
            </p>
          </article>
          <article className="feature-card">
            <div className="feature-number">03</div>
            <h3>PYQ analysis</h3>
            <p>
              Compare previous-year papers to spot repeated topics and question
              patterns.
            </p>
          </article>
        </div>
      </section>

      <section id="how-it-works" className="landing-section">
        <div className="section-intro">
          <p className="eyebrow">How it works</p>
          <h2>
            From upload to
            <br />
            <span>understanding.</span>
          </h2>
        </div>

        <div className="process-list">
          <div className="process-item">
            <span className="process-number">01</span>
            <div>
              <h3>Upload</h3>
              <p>Add a PDF from your course or exam prep material.</p>
            </div>
          </div>
          <div className="process-item">
            <span className="process-number">02</span>
            <div>
              <h3>Process</h3>
              <p>The document is chunked, embedded, and indexed for retrieval.</p>
            </div>
          </div>
          <div className="process-item">
            <span className="process-number">03</span>
            <div>
              <h3>Ask and revisit</h3>
              <p>
                Chat with memory, return to earlier sessions, or branch into a
                new conversation.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section id="about" className="landing-section about-section">
        <div className="about-content">
          <p className="eyebrow">About</p>
          <h2>
            Turn static PDFs into
            <br />
            <span>study conversations.</span>
          </h2>
          <p>
            Academic Document Intelligence is a RAG-powered academic assistant.
            Answers are grounded in your uploaded documents, with chat history
            saved so follow-ups stay coherent.
          </p>
        </div>
        <div className="about-highlight">
          <div className="about-highlight-inner">
            <span>PDF</span>
            <span className="arrow">→</span>
            <span>RETRIEVE</span>
            <span className="arrow">→</span>
            <span>ANSWER</span>
          </div>
        </div>
      </section>

      <footer className="landing-footer">
        <div className="brand">
          Academic Document <span>Intelligence</span>
        </div>
        <p>Chat with your documents. Keep your conversations.</p>
        <button type="button" className="btn btn-secondary" onClick={handleStart}>
          Open workspace
        </button>
      </footer>
    </main>
  );
}

export default LandingPage;
