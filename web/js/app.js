mapboxgl.accessToken = MAPBOX_TOKEN;

const NAPA_CENTER = [-122.2854, 38.4975];
const NAPA_BOUNDS = [[-122.65, 38.15], [-122.0, 38.88]];

let allFeatures = [];
let currentPopup = null;
let selectedSlug = null;

const map = new mapboxgl.Map({
  container: "map",
  style: "mapbox://styles/mapbox/outdoors-v12",
  center: NAPA_CENTER,
  zoom: 10.2,
  maxBounds: [[-123.0, 37.8], [-121.5, 39.2]],
});

map.addControl(new mapboxgl.NavigationControl(), "top-right");

const searchInput = document.getElementById("search");
const filterAva = document.getElementById("filter-ava");
const filterVarietal = document.getElementById("filter-varietal");
const filterGreen = document.getElementById("filter-green");
const wineryList = document.getElementById("winery-list");
const countEl = document.getElementById("count");
const detailPanel = document.getElementById("detail-panel");
const detailContent = document.getElementById("detail-content");
const detailClose = document.getElementById("detail-close");

function truncate(text, maxLen) {
  if (!text || text.length <= maxLen) return text;
  return text.substring(0, maxLen).replace(/\s+\S*$/, "") + "...";
}

function populateFilters(features) {
  const avas = new Set();
  const varietals = new Set();

  features.forEach((f) => {
    const p = f.properties;
    if (p.appellation) avas.add(p.appellation);
    if (p.varietals) {
      (Array.isArray(p.varietals) ? p.varietals : JSON.parse(p.varietals)).forEach((v) => varietals.add(v));
    }
  });

  [...avas].sort().forEach((a) => {
    const opt = document.createElement("option");
    opt.value = a;
    opt.textContent = a;
    filterAva.appendChild(opt);
  });

  [...varietals].sort().forEach((v) => {
    const opt = document.createElement("option");
    opt.value = v;
    opt.textContent = v;
    filterVarietal.appendChild(opt);
  });
}

function getFiltered() {
  const query = searchInput.value.toLowerCase().trim();
  const ava = filterAva.value;
  const varietal = filterVarietal.value;
  const greenOnly = filterGreen.checked;

  return allFeatures.filter((f) => {
    const p = f.properties;
    if (query && !p.name.toLowerCase().includes(query)) return false;

    if (ava && p.appellation !== ava) return false;

    if (varietal) {
      const vars = p.varietals
        ? (Array.isArray(p.varietals) ? p.varietals : JSON.parse(p.varietals))
        : [];
      if (!vars.includes(varietal)) return false;
    }

    if (greenOnly && !p.napa_green) return false;

    return true;
  });
}

function renderList(features) {
  wineryList.innerHTML = "";
  countEl.textContent = features.length;

  features
    .sort((a, b) => a.properties.name.localeCompare(b.properties.name))
    .forEach((f) => {
      const p = f.properties;
      const li = document.createElement("li");
      if (p.slug === selectedSlug) li.classList.add("active");

      let metaHtml = "";
      if (p.appellation) metaHtml += `<span class="ava-tag">${p.appellation}</span>`;
      if (p.napa_green) metaHtml += `<span class="green-badge">Napa Green</span>`;
      if (p.city) metaHtml += `<span>${p.city}</span>`;

      li.innerHTML = `
        <div class="winery-item-name">${p.name}</div>
        <div class="winery-item-meta">${metaHtml}</div>
      `;

      li.addEventListener("click", () => {
        selectWinery(f);
        map.flyTo({ center: f.geometry.coordinates, zoom: 14, duration: 800 });
      });

      wineryList.appendChild(li);
    });
}

function updateMap() {
  const filtered = getFiltered();
  renderList(filtered);

  const filteredGeoJSON = { type: "FeatureCollection", features: filtered };
  const source = map.getSource("wineries");
  if (source) source.setData(filteredGeoJSON);
}

function showPopup(feature) {
  if (currentPopup) currentPopup.remove();

  const p = feature.properties;
  const vars = p.varietals
    ? (Array.isArray(p.varietals) ? p.varietals : JSON.parse(p.varietals))
    : [];

  let html = `<div class="popup-name">${p.name}</div>`;
  if (p.appellation) html += `<div class="popup-ava">${p.appellation}</div>`;
  if (vars.length) html += `<div class="popup-varietals">${vars.slice(0, 4).join(" · ")}</div>`;
  html += `<a href="#" class="popup-link" data-slug="${p.slug}">View Details →</a>`;

  currentPopup = new mapboxgl.Popup({ offset: 15, closeButton: true })
    .setLngLat(feature.geometry.coordinates)
    .setHTML(html)
    .addTo(map);

  currentPopup.getElement().querySelector(".popup-link").addEventListener("click", (e) => {
    e.preventDefault();
    selectWinery(feature);
  });
}

function selectWinery(feature) {
  const p = feature.properties;
  selectedSlug = p.slug;

  const vars = p.varietals
    ? (Array.isArray(p.varietals) ? p.varietals : JSON.parse(p.varietals))
    : [];
  const feats = p.features
    ? (Array.isArray(p.features) ? p.features : JSON.parse(p.features))
    : [];
  const social = p.social_media
    ? (typeof p.social_media === "object" ? p.social_media : JSON.parse(p.social_media))
    : {};

  let html = `<div class="detail-hero">`;
  if (p.image_url) {
    html += `<img src="${p.image_url}" alt="${p.name}" onerror="this.style.display='none';this.nextElementSibling.style.display='block'"><div class="no-image" style="display:none">${p.name}</div>`;
  } else {
    html += `<div class="no-image">${p.name}</div>`;
  }
  html += `</div><div class="detail-body">`;
  html += `<h2>${p.name}</h2>`;

  if (p.napa_green) {
    html += `<div class="detail-green">🌿 Napa Green Certified</div>`;
  }

  if (p.appellation) {
    html += `<div class="detail-ava-list"><span>${p.appellation}</span></div>`;
  }

  if (p.description) {
    html += `<div class="detail-section"><h3>About</h3><p>${truncate(p.description, 400)}</p></div>`;
  }

  if (vars.length) {
    html += `<div class="detail-section"><h3>Varietals</h3><div class="detail-tags">${vars.map((v) => `<span>${v}</span>`).join("")}</div></div>`;
  }

  let contactHtml = "";
  if (p.address) contactHtml += `<p>${p.address}</p>`;
  if (p.phone) contactHtml += `<p>${p.phone}</p>`;
  if (p.hours) contactHtml += `<p>${p.hours}${p.appointment_only ? " (Appointment Only)" : ""}</p>`;
  if (p.min_tasting_price) contactHtml += `<p>Tastings from $${p.min_tasting_price}</p>`;
  if (contactHtml) {
    html += `<div class="detail-section"><h3>Visit</h3>${contactHtml}</div>`;
  }

  if (p.website || Object.keys(social).length) {
    html += `<div class="detail-section"><h3>Online</h3>`;
    if (p.website) html += `<p><a href="${p.website}" target="_blank" rel="noopener">${p.website.replace(/https?:\/\/(www\.)?/, "").replace(/\/$/, "")}</a></p>`;
    if (Object.keys(social).length) {
      html += `<div class="detail-social">${Object.entries(social).map(([k, v]) => `<a href="${v}" target="_blank" rel="noopener">${k}</a>`).join("")}</div>`;
    }
    html += `</div>`;
  }

  if (feats.length) {
    html += `<div class="detail-section"><h3>Features</h3><div class="detail-tags">${feats.map((ft) => `<span>${ft}</span>`).join("")}</div></div>`;
  }

  html += `</div>`;

  detailContent.innerHTML = html;
  detailPanel.classList.remove("hidden");

  document.querySelectorAll(".winery-list li").forEach((li) => li.classList.remove("active"));
  const activeLi = [...document.querySelectorAll(".winery-list li")].find(
    (li) => li.querySelector(".winery-item-name")?.textContent === p.name
  );
  if (activeLi) {
    activeLi.classList.add("active");
    activeLi.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
}

detailClose.addEventListener("click", () => {
  detailPanel.classList.add("hidden");
  selectedSlug = null;
  document.querySelectorAll(".winery-list li.active").forEach((li) => li.classList.remove("active"));
});

searchInput.addEventListener("input", updateMap);
filterAva.addEventListener("change", updateMap);
filterVarietal.addEventListener("change", updateMap);
filterGreen.addEventListener("change", updateMap);

map.on("load", () => {
  fetch("data/wineries.geojson")
    .then((r) => r.json())
    .then((geojson) => {
      allFeatures = geojson.features;
      populateFilters(allFeatures);

      map.addSource("wineries", {
        type: "geojson",
        data: geojson,
        cluster: true,
        clusterMaxZoom: 13,
        clusterRadius: 40,
      });

      map.addLayer({
        id: "clusters",
        type: "circle",
        source: "wineries",
        filter: ["has", "point_count"],
        paint: {
          "circle-color": ["step", ["get", "point_count"], "#C5A55A", 10, "#9B4D55", 30, "#722F37"],
          "circle-radius": ["step", ["get", "point_count"], 18, 10, 24, 30, 32],
          "circle-stroke-width": 2,
          "circle-stroke-color": "#fff",
        },
      });

      map.addLayer({
        id: "cluster-count",
        type: "symbol",
        source: "wineries",
        filter: ["has", "point_count"],
        layout: {
          "text-field": ["get", "point_count_abbreviated"],
          "text-font": ["DIN Pro Medium", "Arial Unicode MS Bold"],
          "text-size": 13,
        },
        paint: { "text-color": "#fff" },
      });

      map.addLayer({
        id: "unclustered-point",
        type: "circle",
        source: "wineries",
        filter: ["!", ["has", "point_count"]],
        paint: {
          "circle-color": "#722F37",
          "circle-radius": 7,
          "circle-stroke-width": 2,
          "circle-stroke-color": "#fff",
        },
      });

      map.on("click", "clusters", (e) => {
        const features = map.queryRenderedFeatures(e.point, { layers: ["clusters"] });
        const clusterId = features[0].properties.cluster_id;
        map.getSource("wineries").getClusterExpansionZoom(clusterId, (err, zoom) => {
          if (err) return;
          map.easeTo({ center: features[0].geometry.coordinates, zoom });
        });
      });

      map.on("click", "unclustered-point", (e) => {
        const feature = e.features[0];
        showPopup(feature);
      });

      map.on("mouseenter", "clusters", () => { map.getCanvas().style.cursor = "pointer"; });
      map.on("mouseleave", "clusters", () => { map.getCanvas().style.cursor = ""; });
      map.on("mouseenter", "unclustered-point", () => { map.getCanvas().style.cursor = "pointer"; });
      map.on("mouseleave", "unclustered-point", () => { map.getCanvas().style.cursor = ""; });

      renderList(allFeatures);
    })
    .catch((err) => {
      console.error("Failed to load winery data:", err);
      wineryList.innerHTML = `<li style="padding:24px;color:#999">Failed to load winery data. Make sure web/data/wineries.geojson exists.</li>`;
    });
});
