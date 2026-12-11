/* Loads <model-viewer> (self-hosted, v4.4.0) for the vehicle pages, with the Draco
   decoder served from this site instead of gstatic. main.js renders the element;
   this only defines it. */
self.ModelViewerElement = self.ModelViewerElement || {};
self.ModelViewerElement.dracoDecoderLocation = new URL('draco/', import.meta.url).href;
import('./model-viewer.min.js');
