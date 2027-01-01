export function CourseFooter() {
  return (
    <footer className="site-footer">
      <div className="footer-inner">
        <p><strong>RoomCraft</strong><span>Group 15 · Course project</span></p>
        <p>Foundations and Application of Generative AI<span>(CITHN2014)</span></p>
        <address>Arcisstraße 21<br />80333 München-Maxvorstadt</address>
        {/* A new tab keeps an unsaved room open. */}
        <a className="footer-support" href="https://buymeacoffee.com/roomcraft" target="_blank" rel="noopener noreferrer" aria-label="Buy us a coffee (opens in a new tab)">
          <svg aria-hidden="true" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M4 9h13v6a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5zM17 10h1.5a2.5 2.5 0 0 1 0 5H17M8 3v2.5M12.5 3v2.5" /></svg>
          Buy us a coffee
        </a>
      </div>
    </footer>
  )
}
