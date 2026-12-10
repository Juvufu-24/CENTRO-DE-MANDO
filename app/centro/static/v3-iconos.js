// Centro de mando · interfaz v3: iconos, emblemas y símbolo del diseño aprobado (INTERFAZ_V3.md, Anexos B y C).
// Son texto fijo de este archivo: se leen como SVG con DOMParser, nunca se insertan como HTML (§ A20.10).
"use strict";

const I={
 hoy:'<path d="M8 3h12M14 3v3"/><circle class="s" cx="14" cy="15.500" r="9.500"/><circle cx="14" cy="15.500" r="9.500"/><path d="M14 9.500v6l4 2.500"/><circle class="k" cx="14" cy="15.500" r="2"/>',
 mandos:'<rect class="s" x="3" y="4" width="22" height="20" rx="5"/><rect x="3" y="4" width="22" height="20" rx="5"/><path d="M9.500 9v10M18.500 9v10"/><rect class="f" x="6" y="15" width="7" height="5" rx="1.600"/><rect class="k" x="15" y="8" width="7" height="5" rx="1.600"/>',
 avisos:'<path class="s" d="M14 4.500a7 7 0 0 0-7 7V17l-2.500 4h19L21 17v-5.500a7 7 0 0 0-7-7z"/><path d="M14 4.500a7 7 0 0 0-7 7V17l-2.500 4h19L21 17v-5.500a7 7 0 0 0-7-7zM14 4.500V2.500M2.500 10.500a11 11 0 0 1 2.500-6M25.500 10.500a11 11 0 0 0-2.500-6"/><path class="k" d="M10.500 22.500h7a3.500 3.500 0 0 1-7 0z"/>',
 registro:'<path class="s" d="M6 4h13a3 3 0 0 1 3 3v17H9a3 3 0 0 1-3-3z"/><path d="M6 21V6a3 3 0 0 1 3-3h13v21H9a3 3 0 0 1 0-6h13"/><path d="M13.500 8h4.500M13.500 12.500h4.500"/><circle class="k" cx="10.300" cy="8" r="1.500"/><circle class="k" cx="10.300" cy="12.500" r="1.500"/>',
 busca:'<circle class="s" cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="8"/><path d="M8 12a4 4 0 0 1 4-4"/><path d="m18.500 18.500 6 6" stroke-width="3.600"/>',
 ajustes:'<path class="s" d="@G"/><path d="@G"/><circle class="k" cx="14" cy="14" r="3.200"/>',
 play:'<path class="f" d="M8 6.200c0-1.900 2-3 3.600-2l11.200 7.700c1.400 1 1.400 3.200 0 4.200l-11.200 7.700c-1.600 1-3.600-.1-3.600-2z"/>',
 cierra:'<path d="m7 7 14 14M21 7 7 21"/>',
 va:'<path d="m10.500 6 8 8-8 8"/>',
 fuera:'<path d="M12 6H7a3 3 0 0 0-3 3v12a3 3 0 0 0 3 3h12a3 3 0 0 0 3-3v-5M16 4h8v8M24 4 13 15"/>',
 candado:'<rect class="s" x="5" y="12.500" width="18" height="12" rx="3.500"/><rect x="5" y="12.500" width="18" height="12" rx="3.500"/><path d="M9 12.500V9a5 5 0 0 1 10 0v3.500"/><path class="k" d="M14 16a1.900 1.900 0 0 1 1 3.500V22h-2v-2.500a1.900 1.900 0 0 1 1-3.500z"/>',
 dedo:'<path d="M6.500 21c1.200-2.600 1.500-5 1.500-7.500a6 6 0 0 1 12 0c0 1.500 0 3-.2 4.500M11.200 23.500c1.300-3 1.800-6.200 1.800-9.500a1.500 1.500 0 0 1 3 0c0 4-.6 7.300-1.800 10.500M4 15.500c.2-.8.200-1.500.2-2.500A9.800 9.800 0 0 1 19 4.600M22.700 8.500c.8 1.400 1.100 3 1.100 4.500 0 3-.3 5.800-1 8.500"/>',
 importar:'<path class="s" d="M3.500 15.500h6l1.500 3.500h6l1.500-3.500h6V22a2.500 2.500 0 0 1-2.500 2.500H6A2.500 2.500 0 0 1 3.500 22z"/><path d="M3.500 15.500h6l1.500 3.500h6l1.500-3.500h6V22a2.500 2.500 0 0 1-2.500 2.500H6A2.500 2.500 0 0 1 3.500 22z"/><path d="M14 3v9.500M9.800 8.700 14 13l4.200-4.300"/>',
 identificar:'<path d="M4 9.500V6.500A2.500 2.500 0 0 1 6.500 4h3M18.500 4h3A2.500 2.500 0 0 1 24 6.500v3M24 18.500v3a2.500 2.500 0 0 1-2.500 2.500h-3M9.500 24h-3A2.500 2.500 0 0 1 4 21.500v-3"/><path class="f" d="M10.500 9h7v3c0 2.300-1 3.700-2.500 4.200V18h2v1.800h-6V18h2v-1.800c-1.500-.5-2.500-1.900-2.500-4.200z"/>',
 alta:'<path class="s" d="M4 5.500h9L24 16.300 16.300 24 4 12.500z"/><path d="M4 4.500h8.600a2 2 0 0 1 1.400.6l9.800 9.700a2 2 0 0 1 0 2.800l-6.200 6.200a2 2 0 0 1-2.800 0L5 14a2 2 0 0 1-.6-1.400z"/><circle class="f" cx="9.200" cy="9.500" r="1.900"/><path d="m13.500 15.500 4 4M17.500 15.500l-4 4" transform="rotate(45 15.500 17.500)"/>',
 enriquecer:'<path class="s" d="m5 18.500 12.500-12.500 5 5L10 23.500l-6 1z"/><path d="m5 18.500 12-12a2.500 2.500 0 0 1 3.500 0l1.500 1.500a2.500 2.500 0 0 1 0 3.500l-12 12-6.200 1.200zM15 8.500l5 5"/><path class="f" d="M8 2.500l1 2.700 2.700 1-2.700 1-1 2.700-1-2.700-2.700-1 2.700-1z"/>',
 publicar:'<circle class="s" cx="14" cy="14" r="10"/><circle cx="14" cy="14" r="10"/><path d="M4.500 14h19M14 4c3.300 3 4.500 6.400 4.500 10S17.300 21 14 24c-3.300-3-4.500-6.400-4.500-10S10.700 7 14 4z"/>',
 csv:'<path class="s" d="M6 3.500h10.500L22 9v15.500H6z"/><path d="M16.500 3.500H8A2.500 2.500 0 0 0 5.500 6v16A2.500 2.500 0 0 0 8 24.500h12a2.500 2.500 0 0 0 2.500-2.500V9.500zM16.500 3.500v6h6"/><path d="M14 21v-8M10.500 16 14 12.500l3.500 3.500"/>',
 revisar:'<path class="s" d="M2.500 14S6.500 6.500 14 6.500 25.500 14 25.500 14 21.500 21.500 14 21.500 2.500 14 2.500 14z"/><path d="M2.500 14S6.500 6.500 14 6.500 25.500 14 25.500 14 21.500 21.500 14 21.500 2.500 14 2.500 14z"/><circle class="f" cx="14" cy="14" r="3.800"/>',
 consolidar:'<path d="M3.500 5.500h3c5 0 5 8.500 10 8.500h6M3.500 14h13M3.500 22.500h3c5 0 5-8.500 10-8.500"/><path d="m19.500 9.500 5 4.500-5 4.500"/>',
 exportar:'<rect class="s" x="3.500" y="4.500" width="21" height="19" rx="3"/><rect x="3.500" y="4.500" width="21" height="19" rx="3"/><path d="M3.500 11h21M11 11v12.500M3.500 17.200h21"/>',
 actualizar:'<circle class="s" cx="14" cy="14" r="9.500"/><path d="M4.500 13a9.600 9.600 0 0 1 16.800-5.300L24 10.500M24 4.500v6h-6M23.500 15a9.600 9.600 0 0 1-16.800 5.300L4 17.500M4 23.500v-6h6"/><circle class="k" cx="14" cy="14" r="2.600"/>',
 ok:'<path d="m6 14.800 5.200 5.200L22 8.500" stroke-width="3.400"/>',
 falla:'<path class="s" d="M14 4 25.500 23.500h-23z"/><path d="M12.300 4.800 2.900 21a2 2 0 0 0 1.700 3h18.800a2 2 0 0 0 1.700-3L15.700 4.800a2 2 0 0 0-3.400 0zM14 11v5.500"/><circle class="f" cx="14" cy="20" r="1.500"/>',
 pieza:'<path class="s" d="M8 4h12v5c0 5-2 8-6 8s-6-3-6-8z"/><path d="M8 4h12v5c0 5-2 8-6 8s-6-3-6-8zM14 17v7M9 24h10M8 8.500h12"/>',
 enviar:'<path class="s" d="M3.500 13 24.500 4l-6 20.500-5.500-8z"/><path d="M3.500 13 24.500 4l-6 20.500-5.500-8zM13 16.500 24.500 4"/>'};
{let g='';const n=8;for(let k=0;k<n;k++){const p=(r,a)=>{const t=(k+a)/n*2*Math.PI-Math.PI/2;return (14+r*Math.cos(t)).toFixed(2)+' '+(14+r*Math.sin(t)).toFixed(2)};g+=(k?'L':'M')+p(11.3,-.17)+'L'+p(11.3,.17)+'L'+p(8.3,.3)+'L'+p(8.3,.7)}I.ajustes=I.ajustes.replaceAll('@G',g+'z')}

const EMBLEMAS = `<symbol id="e-c" viewBox="0 0 40 40"><path d="M37.60 20.00Q41.27 23.75 36.54 26.02Q38.71 30.80 33.48 31.31Q33.88 36.55 28.80 35.24Q27.39 40.30 23.06 37.33Q20.00 41.60 16.94 37.33Q12.61 40.30 11.20 35.24Q6.12 36.55 6.52 31.31Q1.29 30.80 3.46 26.02Q-1.27 23.75 2.40 20.00Q-1.27 16.25 3.46 13.98Q1.29 9.20 6.52 8.69Q6.12 3.45 11.20 4.76Q12.61 -0.30 16.94 2.67Q20.00 -1.60 23.06 2.67Q27.39 -0.30 28.80 4.76Q33.88 3.45 33.48 8.69Q38.71 9.20 36.54 13.98Q41.27 16.25 37.60 20.00z" fill="#ffb930"/><circle cx="20" cy="20" r="15" fill="#ffd36f"/><circle cx="20" cy="20" r="15" fill="none" stroke="#b56a00" stroke-width="1.300"/>
 <path d="M13.200 13.500h13.600c.3 6.700-1.300 10.800-5.100 12v3.300h3.800v2.400h-11v-2.400h3.800v-3.300c-3.800-1.200-5.400-5.300-5.100-12z" fill="#3a1d00"/><path d="M15.300 16.500h9.400c-.1 4.200-1.500 6.700-4.700 7.200-3.200-.5-4.600-3-4.700-7.200z" fill="#f08c00"/>
 <path d="M12.200 14.200a3 3 0 0 1 2.300-5 4 4 0 0 1 6.400-1.500 3.600 3.600 0 0 1 5 1.700 2.900 2.900 0 0 1 1.700 5c-1 .9-2.400.9-3.200.2v2.200a1.200 1.200 0 0 1-2.400 0v-1.600h-6.800c-1 .7-2.200.0-3-1z" fill="#fff"/></symbol>
<symbol id="e-m" viewBox="0 0 40 40"><circle cx="20" cy="20" r="19.500" fill="#6fdcab"/><circle cx="20" cy="20" r="16.600" fill="none" stroke="#0d6b4b" stroke-width="1.300" stroke-dasharray="1.700 2.650"/>
 <path d="M20 14.600c-6.600 0-10.700 6.500-10.700 11.200 0 5.100 4.100 7.400 10.700 7.400s10.700-2.300 10.700-7.400c0-4.700-4.100-11.200-10.700-11.200z" fill="#ffeb9c" stroke="#0d3d2e" stroke-width="1.300"/><path d="M14.500 6.800q5.500 2.200 11 0l-2.600 7.200h-5.800z" fill="#ffeb9c" stroke="#0d3d2e" stroke-width="1.300" stroke-linejoin="round"/><rect x="15.300" y="13" width="9.400" height="2.900" rx="1.450" fill="#a87a00"/>
 <path d="M23.300 21.700a4.100 4.100 0 1 0 0 5.900M16 23.700h5.400M16 25.700h5.400" fill="none" stroke="#0d3d2e" stroke-width="1.700" stroke-linecap="round"/></symbol>
<symbol id="e-t" viewBox="0 0 40 40"><rect x="1" y="5.500" width="38" height="29" rx="5.500" fill="#93c5ff"/><path d="m10.500 34.500 2.200-6.300h14.600l2.200 6.300z" fill="#4c8fdc"/><rect x="5" y="9" width="30" height="17" rx="3" fill="#fff"/><path d="M9 12.200h15M27 12.200h4" stroke="#1d4a80" stroke-width="1.500" stroke-linecap="round"/>
 <rect x="8.500" y="15" width="23" height="8.600" rx="4.300" fill="#12335c"/><circle cx="13.300" cy="19.300" r="2.700" fill="#fff"/><circle cx="26.700" cy="19.300" r="2.700" fill="#fff"/><path d="M13.300 18.100v2.400M12.100 19.300h2.400M26.700 18.100v2.400M25.500 19.300h2.400" stroke="#12335c" stroke-width=".9"/><path d="M18 17.600h4v3.400h-4z" fill="#ffb930"/><circle cx="17.500" cy="31.500" r="1" fill="#12335c"/><circle cx="22.500" cy="31.500" r="1" fill="#12335c"/></symbol>
<symbol id="marca" viewBox="0 0 48 48"><path class="ar" d="M7.59 35.07A19.8 19.8 0 0 1 6.20 15.32" fill="none" stroke="#ffb930" stroke-width="6.4" stroke-linecap="round"/><path class="ar" d="M14.10 6.85A19.8 19.8 0 0 1 33.90 6.85" fill="none" stroke="#6fdcab" stroke-width="6.4" stroke-linecap="round"/><path class="ar" d="M41.80 15.32A19.8 19.8 0 0 1 40.41 35.07" fill="none" stroke="#93c5ff" stroke-width="6.4" stroke-linecap="round"/><g transform="rotate(30 24 24)"><circle cx="24" cy="24" r="12" fill="#fff"/><path d="M19.6 14.5 22.700 9.300a1.500 1.500 0 0 1 2.600 0L28.400 14.500z" fill="#fff"/><path d="M24 15v6.500" stroke="#0b4a39" stroke-width="3.400" stroke-linecap="round"/></g></symbol>`;

const SVGNS = "http://www.w3.org/2000/svg";
function leeSvg(atributos, dentro) {
  const doc = new DOMParser().parseFromString(`<svg xmlns="${SVGNS}" ${atributos}>${dentro}</svg>`, "image/svg+xml");
  return document.importNode(doc.documentElement, true);
}
// Un icono de la rejilla de 28. Adorna: el nombre lo pone el botón o el texto de al lado.
const ico = (nombre) => leeSvg('class="i" viewBox="0 0 28 28" aria-hidden="true"', I[nombre]);
// Los <symbol> van una sola vez en la página; emblema() los usa.
const sprite = () => leeSvg('class="sprite" aria-hidden="true"', EMBLEMAS);
function emblema(id, clase) {
  const s = leeSvg(`viewBox="${id === "marca" ? "0 0 48 48" : "0 0 40 40"}" aria-hidden="true"`, `<use href="#${id}"/>`);
  s.setAttribute("class", clase || "b");
  return s;
}
