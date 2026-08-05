let DISTRICTS = {};

async function loadDistricts() {
  try {
    const res = await fetch('/static/data/districts.json');
    DISTRICTS = await res.json();
  } catch (e) {
    console.error('districts load failed', e);
  }
  document.querySelectorAll('.leg').forEach(populateDistrictSelect);
}

function populateDistrictSelect(legEl) {
  const distSel = legEl.querySelector('.destDistrict');
  if (!distSel || distSel.dataset.filled) return;
  Object.keys(DISTRICTS).forEach(d => {
    const opt = document.createElement('option');
    opt.value = d;
    opt.textContent = d;
    distSel.appendChild(opt);
  });
  distSel.dataset.filled = '1';
}

function populateUpazilaSelect(legEl) {
  const distSel = legEl.querySelector('.destDistrict');
  const upaSel = legEl.querySelector('.destUpazila');
  const district = distSel.value;
  upaSel.innerHTML = '';
  if (!district) {
    upaSel.appendChild(new Option('-- আগে জেলা নির্বাচন করুন --', ''));
    return;
  }
  upaSel.appendChild(new Option('-- উপজেলা নির্বাচন করুন --', ''));
  (DISTRICTS[district] || []).forEach(u => {
    upaSel.appendChild(new Option(u, u));
  });
  upaSel.appendChild(new Option('✎ অন্যান্য (সরাসরি লিখুন)', '__custom__'));
}

function updateDestinationHidden(legEl) {
  const distSel = legEl.querySelector('.destDistrict');
  const upaSel = legEl.querySelector('.destUpazila');
  const customInput = legEl.querySelector('.destCustom');
  const hidden = legEl.querySelector('.destinationHidden');
  const district = distSel.value;
  const upazila = upaSel.value;

  if (upazila === '__custom__') {
    customInput.style.display = 'block';
    hidden.value = customInput.value.trim();
  } else {
    customInput.style.display = 'none';
    if (upazila && district) {
      hidden.value = `${upazila}, ${district}`;
    } else {
      hidden.value = '';
    }
  }
}

function renumberLegs() {
  document.querySelectorAll('#legsContainer .leg').forEach((el, i) => {
    const num = el.querySelector('.legNum');
    if (num) num.textContent = (i + 1);
  });
}

function addLeg() {
  const tpl = document.getElementById('legTemplate');
  const clone = tpl.content.cloneNode(true);
  document.getElementById('legsContainer').appendChild(clone);
  renumberLegs();
  const legEl = document.getElementById('legsContainer').lastElementChild;
  populateDistrictSelect(legEl);
  populateUpazilaSelect(legEl);
}

document.getElementById('legsContainer').addEventListener('change', function (e) {
  const legEl = e.target.closest('.leg');
  if (!legEl) return;
  if (e.target.classList.contains('destDistrict')) {
    populateUpazilaSelect(legEl);
    updateDestinationHidden(legEl);
  } else if (e.target.classList.contains('destUpazila')) {
    updateDestinationHidden(legEl);
  }
});

document.getElementById('legsContainer').addEventListener('input', function (e) {
  if (e.target.classList.contains('destCustom')) {
    updateDestinationHidden(e.target.closest('.leg'));
  }
});

document.getElementById('legsContainer').addEventListener('click', function (e) {
  if (e.target.classList.contains('leg-remove-btn')) {
    const legEl = e.target.closest('.leg');
    const allLegs = document.querySelectorAll('#legsContainer .leg');
    if (allLegs.length <= 1) {
      alert('অন্তত একটি গন্তব্য থাকতে হবে।');
      return;
    }
    legEl.remove();
    renumberLegs();
  }
});

document.getElementById('addLegBtn').addEventListener('click', addLeg);

loadDistricts().then(addLeg);

document.getElementById('billForm').addEventListener('submit', function (e) {
  const legs = document.querySelectorAll('#legsContainer .leg');
  if (legs.length === 0) {
    e.preventDefault();
    alert('অন্তত একটি গন্তব্য যোগ করুন।');
    return;
  }
  for (const legEl of legs) {
    updateDestinationHidden(legEl);
    const hidden = legEl.querySelector('.destinationHidden');
    if (!hidden.value.trim()) {
      e.preventDefault();
      alert('প্রতিটি গন্তব্যের জেলা ও উপজেলা (অথবা সরাসরি নাম) নির্বাচন করুন।');
      return;
    }
  }
});
