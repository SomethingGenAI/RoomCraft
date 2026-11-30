export function CustomPieceDialog() {
  return (
  <dialog id="shape-dialog" aria-labelledby="shape-title">
  <form id="shape-form">
    <div className="dialog-head"><div><h2 id="shape-title">Make your own piece</h2><p>Choose how it looks from above. Drag the corner or enter its size.</p></div><button type="button" className="icon-button" data-close="shape-dialog" aria-label="Close"><span data-icon="close"></span></button></div>
    <div className="dialog-body shape-body">
      <div className="shape-options">
        <label><input type="radio" name="shape" value="rectangle" defaultChecked /> Rectangle</label>
        <label><input type="radio" name="shape" value="oval" /> Oval</label>
        <label><input type="radio" name="shape" value="corner" /> L-shape</label>
      </div>
      <div id="shape-preview" className="shape-preview"><div id="shape-footprint"><button type="button" id="shape-grip" aria-label="Drag to resize"></button></div><p id="shape-size"></p></div>
      <label className="field">Name<input name="name" maxLength={120} defaultValue="Custom piece" required /></label>
      <div className="shape-fields">
        <label className="field">Left to right (cm)<input name="w" type="number" min="10" max="850" defaultValue="70" required /></label>
        <label className="field">Front to back (cm)<input name="d" type="number" min="10" max="850" defaultValue="50" required /></label>
        <label className="field">Height (cm)<input name="h" type="number" min="1" max="850" defaultValue="75" required /></label>
      </div>
      <p id="shape-error" className="feedback error" role="status" hidden></p>
    </div>
    <div className="dialog-foot"><button type="button" className="secondary" data-close="shape-dialog">Cancel</button><button className="primary" type="submit">Add to the plan</button></div>
  </form>
</dialog>
  );
}
