const MACHINES_HI = {
  'Tractor + Rotavator': 'ट्रैक्टर + रोटावेटर',
  'Seed Drill': 'सीड ड्रिल',
  'Combine Harvester': 'कम्बाइन हार्वेस्टर',
  'Straw Reaper': 'स्ट्रॉ रीपर',
  Sprayer: 'स्प्रेयर',
  'Water Pump': 'पानी का पंप',
};

const VILLAGES_HI = {
  Depalpur: 'देपालपुर',
  Sanwer: 'सांवेर',
  Mhow: 'महू',
  Betma: 'बेटमा',
  Hatod: 'हातोद',
  Gautampura: 'गौतमपुरा',
  Rau: 'राऊ',
  Manpur: 'मानपुर',
  Simrol: 'सिमरोल',
  Kampel: 'कम्पेल',
  Khudel: 'खुड़ैल',
  Dakachya: 'डकाच्या',
  Tillor: 'तिल्लौर',
  Harsola: 'हरसोला',
  Machal: 'माचल',
  Chandrawatiganj: 'चंद्रावतीगंज',
  Dewas: 'देवास',
  Sonkatch: 'सोनकच्छ',
  Bagli: 'बागली',
  Hatpipliya: 'हाटपिपल्या',
  Khategaon: 'खातेगांव',
  Kannod: 'कन्नौद',
  Barotha: 'बरोठा',
  Kshipra: 'क्षिप्रा',
  Bhaurasa: 'भौंरासा',
  Nevri: 'नेवरी',
  Siroliya: 'सिरोलिया',
  Pithampur: 'पीथमपुर',
  Badnawar: 'बदनावर',
  Sardarpur: 'सरदारपुर',
  Dharampuri: 'धरमपुरी',
  Nalchha: 'नालछा',
  Tirla: 'तिरला',
  Sagore: 'सागौर',
  Ghatabillod: 'घाटाबिल्लोद',
  Lebad: 'लेबड़',
  Kesur: 'केसूर',
  Digthan: 'दिग्ठान',
  Bagdi: 'बगड़ी',
  'Tonk Khurd': 'टोंक खुर्द',
  'No village': 'कोई गांव नहीं',
};

const UNITS_HI = { hour: 'घंटा', acre: 'एकड़', day: 'दिन', lot: 'लॉट' };

export function machineName(text, lang) {
  if (!text || lang !== 'hi') return text || '';
  return Object.entries(MACHINES_HI).reduce((result, [en, hi]) => result.replace(en, hi), text);
}

export function villageName(name, lang) {
  return (lang === 'hi' && VILLAGES_HI[name]) || name || '—';
}

export function unitName(unit, lang) {
  return (lang === 'hi' && UNITS_HI[unit]) || unit;
}

export function machineSlug(name) {
  return name.toLowerCase().replace(/[^a-z]+/g, '_');
}
