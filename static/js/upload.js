/* Resize and re-encode in the browser (strips EXIF/metadata), then upload.
   The server only ever sees a small JPEG/PNG/WebP or a PDF proof. */
(function () {
  var input = document.getElementById('upload-input');
  if (!input) return;
  var list = document.getElementById('upload-list');
  var status = document.getElementById('upload-status');
  var csrf = document.querySelector('input[name="csrf_token"]').value;
  var endpoint = input.dataset.endpoint;
  var field = input.dataset.field;
  var multipartField = input.dataset.multipart;
  var single = field === 'proof_file_id';

  function note(text) { if (status) status.textContent = text; }

  function resize(file, maxSide, quality) {
    return new Promise(function (resolve, reject) {
      var url = URL.createObjectURL(file);
      var img = new Image();
      img.onload = function () {
        var scale = Math.min(1, maxSide / Math.max(img.width, img.height));
        var canvas = document.createElement('canvas');
        canvas.width = Math.max(1, Math.round(img.width * scale));
        canvas.height = Math.max(1, Math.round(img.height * scale));
        canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
        URL.revokeObjectURL(url);
        canvas.toBlob(function (blob) { blob ? resolve(blob) : reject(new Error('encode failed')); }, 'image/jpeg', quality);
      };
      img.onerror = function () { URL.revokeObjectURL(url); reject(new Error('read failed')); };
      img.src = url;
    });
  }

  async function sendOne(file) {
    var payload = file;
    if (file.type.indexOf('image/') === 0) payload = await resize(file, 720, 0.72);
    var form = new FormData();
    form.append('csrf_token', csrf);
    form.append(multipartField, payload, payload.type === 'application/pdf' ? 'proof.pdf' : 'photo.jpg');
    var res = await fetch(endpoint, { method: 'POST', body: form, headers: { 'X-CSRF-Token': csrf } });
    if (!res.ok) throw new Error('Upload failed (' + res.status + ')');
    return await res.json();
  }

  input.addEventListener('change', async function () {
    note('Uploading…');
    var files = Array.prototype.slice.call(input.files || []);
    for (var i = 0; i < files.length; i++) {
      try {
        var result = await sendOne(files[i]);
        if (single) {
          var old = list.querySelector('input[name="' + field + '"]');
          if (old) old.remove();
          var oldPreview = list.querySelector('.preview');
          if (oldPreview) oldPreview.remove();
        }
        var hidden = document.createElement('input');
        hidden.type = 'hidden';
        hidden.name = field;
        hidden.value = result.id;
        list.appendChild(hidden);
        if (payloadIsImage(files[i])) {
          var preview = document.createElement('img');
          preview.className = 'preview';
          preview.src = URL.createObjectURL(files[i]);
          preview.alt = 'Upload preview';
          preview.width = 72;
          list.appendChild(preview);
        }
        note('Uploaded — pending admin review.');
      } catch (err) {
        note(err.message || 'Upload failed.');
      }
    }
    input.value = '';
  });

  function payloadIsImage(file) { return file.type.indexOf('image/') === 0; }

  list.addEventListener('click', async function (event) {
    var button = event.target.closest('[data-remove]');
    if (!button) return;
    var wrapper = button.closest('[data-file-id]');
    if (!wrapper) return;
    var res = await fetch(button.dataset.remove, {
      method: 'DELETE', headers: { 'X-CSRF-Token': csrf }
    });
    if (res.ok) { wrapper.remove(); note('Photo removed.'); }
  });
})();
