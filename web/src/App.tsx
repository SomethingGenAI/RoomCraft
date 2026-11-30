export default function App() {
  return (<>
<header className="top">
  <div className="top-inner">
    <a className="brand" href="#welcome" id="home-link"><span className="brand-mark" data-icon="layout"></span>RoomCraft</a>
  </div>
</header>
<main id="plan" className="mx-auto w-full">
  <section className="welcome" id="welcome">
  <div className="welcome-copy"><h1 tabIndex={-1}>Make room for the way you live.</h1><p>Try the furniture you love in the room you have. See what fits before you buy.</p><div className="welcome-actions"><button type="button" className="primary" id="start-room" disabled>Create my room</button><button type="button" className="text-button" id="start-sample" disabled>Try the 17 m² example</button></div><button type="button" className="text-button" id="welcome-restore" hidden>Open saved project</button></div>
  <img src="make-room.webp" alt="Sunlit living room with a linen sofa and warm walnut furniture" />
</section>
<nav hidden id="steps" className="steps" aria-label="Planning steps">
    <button type="button" data-step="0" aria-current="step"><span>1</span> Plan</button>
    <button type="button" data-step="5"><span>2</span> Photos</button><button type="button" data-step="1"><span>3</span> Ideas</button>
    <button type="button" data-step="2"><span>4</span> Picks</button>
    <button type="button" data-step="3"><span>5</span> Furnish</button>
    <button type="button" data-step="4"><span>6</span> Review</button>
  </nav>
  <header className="stage-header" id="stage-header" hidden>
    <div><h1 id="stage-title" tabIndex={-1}></h1><p id="stage-description"></p></div>
    <div className="stage-actions"><button type="button" className="secondary" id="stage-back" hidden>Back</button><button type="button" className="primary" id="stage-next"></button></div>
  </header>
  <p id="stage-error" className="feedback" role="status" hidden></p>
</main>
</>);
}
