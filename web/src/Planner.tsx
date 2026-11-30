export function Planner() {
  return (<>
<section className="card planner" id="planner-card" aria-labelledby="plan-title">
        <div className="section-title plan-title"><div><h2 id="plan-title">Floor plan</h2><p id="room-summary"></p></div><span className="state" id="fit-state"></span></div>
        <div id="view-switch" className="view-switch" aria-label="Room view">
          <div className="view-tabs"><button type="button" id="tab-floor" aria-controls="floor-panel" aria-pressed="true"><span data-icon="map"></span> 2D plan</button><button type="button" id="tab-photo" aria-controls="photo-panel" aria-pressed="false"><span data-icon="camera"></span> Room preview</button></div>
        </div>
        <div id="floor-panel">
        <div className="plan-toolbar" id="plan-toolbar">
          <div className="plan-tool-group" aria-label="Room elements">
            <button type="button" data-plan-tool="wall" aria-pressed="false">Walls</button>
            <button type="button" data-plan-tool="door" aria-pressed="false">Door</button>
            <button type="button" data-plan-tool="window" aria-pressed="false">Window</button>
            <button type="button" data-plan-tool="radiator" aria-pressed="false">Radiator</button>
            <button type="button" data-plan-tool="slope" aria-pressed="false">Low ceiling</button>
          </div>
          
        </div>
        <div className="canvas-workspace">
          <div className="drawing-column">
        <div className="surface">
          <div className="view-tools"><button id="toggle-ruler" type="button" className="icon-button" title="Measure between two points" aria-label="Measure between two points" aria-pressed="false"><span data-icon="measure"></span></button><button id="toggle-clearance" type="button" className="icon-button" title="Show space to open and use furniture" aria-label="Show space to open and use furniture" aria-pressed="false"><span data-icon="layers"></span></button></div>
          <canvas id="floor" width="620" height="425" role="img"></canvas>
          <div className="plan-placeholder" id="plan-placeholder" hidden></div>
        </div>
        <div className="plan-legend"><span><i className="legend-furniture"></i> Furniture</span><span><i className="legend-window"></i> Window</span><span><i className="legend-door"></i> Door swing</span><span><i className="legend-radiator"></i> Radiator</span></div>
        <div id="move-tools" className="move-tools">
          <details id="measurements"><summary>Measure between items</summary>
            <div className="measurement-selectors field-row"><label className="field">From<select id="distance-from"></select></label><label className="field">To<select id="distance-to"></select></label></div>
            <p id="distance-result" role="status"></p>
            <div id="ruler-values"></div>
          </details>
        </div>
        </div>
        <section id="plan-inspector" className="plan-inspector" aria-label="Room and furniture measurements">
          <label className="field plan-selection" id="plan-selection" hidden>Edit measurements<select id="select-plan-piece"></select></label>
          <div className="inspector-heading"><span id="inspector-type">Room</span><h3 id="inspector-title">Room size</h3></div>
          <form id="inspector-form">
            <div id="inspector-fields"></div>
            <div id="inspector-photo" hidden>
              <img id="furniture-reference" alt="Reference for selected furniture" hidden />
              <label className="reference-upload"><span id="furniture-photo-label">Add furniture photo</span><input id="furniture-photo-file" type="file" accept="image/jpeg,image/png,image/webp,image/avif" /></label>
            </div>
            <div className="inspector-actions"><button type="submit" className="primary" id="inspector-apply">Update</button><button type="button" className="text-button" id="inspector-rotate" hidden>Turn 90°</button><button type="button" className="text-button" id="inspector-remove" hidden>Remove</button></div>
          </form>
          <p className="inspector-hint" id="inspector-hint">Drag a wall to resize. Select a piece to edit it.</p>
          <p id="inspector-status" className="feedback" role="status" hidden></p>
        </section>
        </div>
        <section id="furniture-tray" className="furniture-tray" aria-label="Existing furniture">
          <header><div><h3>Add furniture you own</h3><p>Click to add, or drag onto the plan.</p></div>
          <label className="reference-upload"><span>Upload furniture photo</span><input id="new-furniture-photo" type="file" accept="image/jpeg,image/png,image/webp,image/avif" /></label></header>
          <div id="furniture-templates" className="furniture-templates"></div>
        </section>
        </div>
</section>
</>);
}
