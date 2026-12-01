import './photos.css'

/** Photos-step markup copied from prototype 1b3010d; behaviour follows separately. */
export default function PhotosPage() {
  return (
    <div id="stage-photos" className="stage-layout stage-photos">
      <section id="photo-intake" className="card photo-intake" aria-label="Add room photos">
        <label id="photo-drop" className="photo-drop">
          <span className="section-icon" data-icon="camera"></span><strong>Room photos</strong><span>Drag photos here</span><span className="upload-cta">Browse files</span>
          <input id="photo-files" type="file" accept="image/jpeg,image/png,image/webp,image/avif,image/gif" multiple aria-label="Upload room photos" />
        </label>
        <div className="photo-intake-actions"><button type="button" className="secondary" id="sample-photos">Use sample photos</button><button type="button" className="text-button" id="skip-photos">Skip photos</button></div>
        <p id="intake-message" role="status">Prototype copy only: photo preview, sample photos and Skip photos are not connected yet. Use Continue to ideas above.</p><div id="photo-replace-slot"></div>
      </section>
      <div id="photos-planner-slot"></div>
    </div>
  )
}
