import { Planner } from './Planner.tsx'
import { CustomPieceDialog } from './CustomPieceDialog.tsx'
import './room-editor.css'

export default function RoomEditor() {
  return (
    <div className="room-editor">
  <div id="stage-room" className="stage-layout">
    <section className="card setup" aria-label="Room options">
      <form id="setup">
        <label className="field">Room starting point<select id="preset" aria-label="Room starting point"></select></label>
        <div className="sample-actions"><button type="button" className="secondary" id="load-sample">Open 17 m² example</button></div>
        <button type="button" className="text-button" id="restore-project" hidden>Open saved project</button><p className="upload-count" id="upload-count" role="status"></p>
        <div className="room-replace" id="room-replace" hidden><p id="room-replace-text" role="status"></p><button type="button" className="secondary" id="keep-room">Keep my room</button><button type="button" className="primary" id="replace-room">Switch room</button></div>
        <div id="sample-details" className="sample-details" hidden>
          <p>Estimated 340 × 500 cm from the supplied 17 m². All measurements are editable.</p>
          <button className="text-button" type="button" id="save-sample">Remember these measurements</button>
          <p id="sample-save-status" role="status" hidden></p>
        </div>
        <input type="hidden" name="w" /><input type="hidden" name="d" />
      </form>
    </section>
    <div className="room-intake"><div id="room-upload-slot"></div><div id="room-planner-slot" className="planner-slot">
      <Planner />
    </div></div>
  </div>
      <CustomPieceDialog />
    </div>
  )
}
