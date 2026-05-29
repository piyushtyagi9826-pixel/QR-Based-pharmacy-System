// ─── STATE ────────────────────────────────────────────────
let medicines = [];
let currentRx = null;      // stores the API response

// ─── DOM Elements ─────────────────────────────────────────
const container   = document.getElementById('medicines-container');
const addMedicine = document.getElementById('add-medicine');
const generateBtn = document.getElementById('generate-qr');

const qrPatient   = document.getElementById('qr-patient-name');
const qrLinkEl    = document.getElementById('qr-link');
const btnPrint    = document.getElementById('btn-print');
const btnDownload = document.getElementById('btn-download');
const btnWhatsapp = document.getElementById('btn-whatsapp');
const newRxBtn    = document.getElementById('new-prescription');

// ─── Helpers ──────────────────────────────────────────────
function showPage(id) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function createMedicineEntry(index) {
  const div = document.createElement('div');
  div.className = 'medicine-entry';
  div.innerHTML = `
    <button class="remove-med" type="button">×</button>
    <div class="form-group">
      <label>Medicine Name *</label>
      <input class="med-name" type="text" placeholder="e.g. Metformin 500mg" required>
    </div>
    <div class="form-group">
      <label>Instructions</label>
      <select class="med-instruction">
        <option>Before food</option>
        <option>After food</option>
        <option>With food</option>
        <option>Empty stomach</option>
        <option>Anytime</option>
      </select>
    </div>
    <div class="form-group">
      <label>Times per day</label>
      <select class="med-frequency">
        <option value="1">Once a day</option>
        <option value="2">Twice a day</option>
        <option value="3">Three times a day</option>
        <option value="4">Four times a day</option>
      </select>
    </div>
    <div style="display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:16px;">
      <div class="form-group"><label>Morning</label><input class="med-time-m" type="time" value="08:00"></div>
      <div class="form-group"><label>Afternoon</label><input class="med-time-a" type="time" value="14:00"></div>
      <div class="form-group"><label>Night</label><input class="med-time-n" type="time" value="21:00"></div>
    </div>
  `;
  div.querySelector('.remove-med').onclick = () => {
    div.remove();
    medicines = medicines.filter((_, i) => i !== index);
  };
  return div;
}

// ─── Add medicine ─────────────────────────────────────────
addMedicine.onclick = () => {
  const index = medicines.length;
  medicines.push({});
  container.appendChild(createMedicineEntry(index));
};

// Initial one medicine entry
addMedicine.click();

// ─── Generate QR (calls Flask API) ────────────────────────
generateBtn.onclick = async () => {
  const name  = document.getElementById('patientName').value.trim();
  const phone = document.getElementById('patientPhone').value.trim();
  const age   = document.getElementById('patientAge').value.trim();

  if (!name || !phone) {
    alert("Please fill patient name and phone number.");
    return;
  }

  // Collect medicines from form
  const entries = container.querySelectorAll('.medicine-entry');
  const meds = [];
  entries.forEach(el => {
    const medName = el.querySelector('.med-name').value.trim();
    if (medName) {
      meds.push({
        name: medName,
        instruction: el.querySelector('.med-instruction').value,
        frequency: parseInt(el.querySelector('.med-frequency').value),
        timeMorning: el.querySelector('.med-time-m').value,
        timeAfternoon: el.querySelector('.med-time-a').value,
        timeNight: el.querySelector('.med-time-n').value,
      });
    }
  });

  if (meds.length === 0) {
    alert("Add at least one medicine with a name.");
    return;
  }

  // Disable button while saving
  generateBtn.disabled = true;
  generateBtn.textContent = 'Saving...';

  try {
    const res = await fetch('/api/prescription', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, phone, age, medicines: meds })
    });

    // Read response as text first to avoid "Unexpected end of JSON" errors
    const responseText = await res.text();

    if (!res.ok) {
      let errorMsg = 'Failed to save prescription';
      try {
        const errData = JSON.parse(responseText);
        errorMsg = errData.error || errorMsg;
      } catch (_) { /* response wasn't JSON */ }
      throw new Error(errorMsg);
    }

    if (!responseText) {
      throw new Error('Server returned an empty response. Please try again.');
    }

    currentRx = JSON.parse(responseText);

    // Update QR display page
    qrPatient.textContent = currentRx.patient_name;
    qrLinkEl.textContent  = currentRx.schedule_url;
    document.getElementById('qr-created-time').textContent = currentRx.created_at;

    // Show real QR code image from base64
    const qrPlaceholder = document.getElementById('qr-placeholder');
    qrPlaceholder.innerHTML = `
      <img
        id="qr-image"
        src="data:image/png;base64,${currentRx.qr_png_base64}"
        alt="QR Code for ${name}"
        style="width:260px; height:260px; border-radius:8px;"
      />
    `;

    showPage('page-qr');

  } catch (err) {
    alert('Error: ' + err.message);
  } finally {
    generateBtn.disabled = false;
    generateBtn.textContent = 'Generate QR Code →';
  }
};

// ─── Print ────────────────────────────────────────────────
btnPrint.onclick = () => {
  window.print();
};

// ─── Download PNG ─────────────────────────────────────────
btnDownload.onclick = () => {
  if (!currentRx) return alert("No QR code generated yet.");

  const a = document.createElement('a');
  a.href = `/api/qr-image/${currentRx.rx_code}`;
  a.download = `PharmacyQR_${currentRx.patient_name.replace(/\s+/g, '_')}.png`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
};

// ─── WhatsApp Share (sends to patient's phone) ────────────
btnWhatsapp.onclick = () => {
  if (!currentRx) return;
  const phone = cleanPhone(currentRx.patient_phone);
  const text = `Hi! Your medicine reminder is ready 💊\nScan or open this link to view your schedule & set alarms:\n${currentRx.schedule_url}\n\nPowered by PharmacyQR`;
  window.open(`https://wa.me/${phone}?text=${encodeURIComponent(text)}`, '_blank');
};

// ─── Clean phone number for wa.me (digits only, with country code) ──
function cleanPhone(raw) {
  let digits = raw.replace(/[^0-9]/g, '');
  // If Indian number without country code, prepend 91
  if (digits.length === 10) digits = '91' + digits;
  return digits;
}

// ─── New Prescription ─────────────────────────────────────
newRxBtn.onclick = () => {
  document.getElementById('patientName').value = '';
  document.getElementById('patientPhone').value = '';
  document.getElementById('patientAge').value = '';
  container.innerHTML = '';
  medicines = [];
  currentRx = null;
  addMedicine.click();
  showPage('page-add');
};