class CustomNavbar extends HTMLElement {
  connectedCallback() {
    this.attachShadow({ mode: 'open' });
    this.shadowRoot.innerHTML = `
      <style>
        nav {
          background: linear-gradient(135deg, #1e3a8a 0%, #1e40af 100%);
          padding: 1rem 2rem;
          display: flex;
          justify-content: space-between;
          align-items: center;
          box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        }
        .logo {
          color: white;
          font-weight: bold;
          font-size: 1.5rem;
          display: flex;
          align-items: center;
          gap: 0.5rem;
        }
        .nav-links {
          display: flex;
          gap: 1.5rem;
          list-style: none;
          margin: 0;
          padding: 0;
        }
        a {
          color: white;
          text-decoration: none;
          font-weight: 500;
          transition: opacity 0.2s;
          display: flex;
          align-items: center;
          gap: 0.25rem;
        }
        a:hover {
          opacity: 0.8;
        }
        .user-score {
          background-color: rgba(255, 255, 255, 0.2);
          padding: 0.25rem 0.75rem;
          border-radius: 9999px;
          font-weight: bold;
          display: flex;
          align-items: center;
          gap: 0.25rem;
        }
        @media (max-width: 768px) {
          nav {
            flex-direction: column;
            gap: 1rem;
            padding: 1rem;
          }
          .nav-links {
            flex-direction: column;
            gap: 0.5rem;
            width: 100%;
          }
          a {
            padding: 0.5rem 0;
            justify-content: center;
          }
        }
      </style>
      <nav>
        <a href="/" class="logo">
          <i data-feather="shield"></i>
          <span>CyberGuard</span>
        </a>
        <ul class="nav-links">
          <li><a href="#"><i data-feather="home"></i> Home</a></li>
          <li><a href="#"><i data-feather="award"></i> Badges</a></li>
          <li><a href="#"><i data-feather="bar-chart-2"></i> Leaderboard</a></li>
          <li>
            <span class="user-score">
              <i data-feather="star"></i>
              <span id="score-display">0 pts</span>
            </span>
          </li>
        </ul>
      </nav>
    `;
    
    // Update score display
    const scoreDisplay = this.shadowRoot.getElementById('score-display');
    if (scoreDisplay) {
      // In a real app, this would get the actual user score from your state management
      scoreDisplay.textContent = '0 pts';
    }
  }
}

customElements.define('custom-navbar', CustomNavbar);