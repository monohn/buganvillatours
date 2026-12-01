/**
 * ============================================================================
 * BUGANVILLA TOURS E.I.R.L. - MULTI-LANGUAGE ENGINE (ES, EN, PT, FR, DE)
 * Translates UI chrome, sections, modals, dashboards, packages & destinations.
 * ============================================================================
 */

const SUPPORTED_LANGUAGES = {
  es: { code: 'ES', name: 'Español' },
  en: { code: 'EN', name: 'English' },
  pt: { code: 'PT', name: 'Português' },
  fr: { code: 'FR', name: 'Français' },
  de: { code: 'DE', name: 'Deutsch' }
};

let currentLang = localStorage.getItem('buganvilla_lang') || 'es';
if (!SUPPORTED_LANGUAGES[currentLang]) currentLang = 'es';

// Rich HTML blocks (contain <i> or inline markup)
const HTML_TRANSLATIONS = {
  '#pubHeroTitle': {
    es: 'Vive la magia entre el <i>desierto</i> y el <i>mar</i> de Ica',
    en: 'Experience the magic between the <i>desert</i> and the <i>sea</i> of Ica',
    pt: 'Viva a magia entre o <i>deserto</i> e o <i>mar</i> de Ica',
    fr: 'Vivez la magie entre le <i>désert</i> et la <i>mer</i> d’Ica',
    de: 'Erleben Sie die Magie zwischen <i>Wüste</i> und <i>Meer</i> in Ica'
  },
  '.manifesto-title': {
    es: 'Desde <i>2001</i> llevamos viajeros al desierto, al mar y a las pampas de Ica. Un equipo local, rutas claras y la luz dorada del sur en cada salida.',
    en: 'Since <i>2001</i> we have guided travelers through the desert, sea, and plains of Ica. A local team, clear routes, and the golden light of the south on every departure.',
    pt: 'Desde <i>2001</i> levamos viajantes ao deserto, ao mar e às pampas de Ica. Uma equipe local, rotas claras e a luz dourada do sul em cada saída.',
    fr: 'Depuis <i>2001</i>, nous guidons les voyageurs entre désert, océan et plaines d’Ica. Une équipe locale, des itinéraires clairs et la lumière dorée du sud à chaque départ.',
    de: 'Seit <i>2001</i> begleiten wir Reisende durch Wüste, Meer und Ebenen von Ica. Ein lokales Team, klare Routen und das goldene Licht des Südens bei jeder Tour.'
  },
  '.story-title': {
    es: 'Una hora <i>entre dunas.</i>',
    en: 'One hour <i>among dunes.</i>',
    pt: 'Uma hora <i>entre dunas.</i>',
    fr: 'Une heure <i>dans les dunes.</i>',
    de: 'Eine Stunde <i>in den Dünen.</i>'
  }
};

// Exact Spanish -> [EN, PT, FR, DE]
const RAW_DICT = {
  // Navbar & Auth Menu
  'Inicio': ['Home', 'Início', 'Accueil', 'Startseite'],
  'Experiencias UTV': ['UTV Experiences', 'Experiências UTV', 'Expériences UTV', 'UTV-Erlebnisse'],
  'Destinos': ['Destinations', 'Destinos', 'Destinations', 'Reiseziele'],
  'Paquetes': ['Packages', 'Pacotes', 'Forfaits', 'Pakete'],
  'Nosotros': ['About Us', 'Sobre Nós', 'À Propos', 'Über Uns'],
  'Contacto': ['Contact', 'Contato', 'Contact', 'Kontakt'],
  'Mi viaje': ['My Trip', 'Minha Viagem', 'Mon Voyage', 'Meine Reise'],
  'Mi Viaje': ['My Trip', 'Minha Viagem', 'Mon Voyage', 'Meine Reise'],
  'Acceder': ['Sign In', 'Entrar', 'Connexion', 'Anmelden'],
  'Ingresar al Sistema': ['Sign In', 'Entrar no Sistema', 'Accéder au Portail', 'Anmelden'],
  'Mi Panel Cliente': ['My Client Portal', 'Meu Painel', 'Mon Espace Client', 'Mein Kundenbereich'],
  'Panel de Administración': ['Admin Panel', 'Painel Admin', 'Panneau Admin', 'Admin-Bereich'],
  'Cerrar Sesión': ['Sign Out', 'Sair', 'Déconnexion', 'Abmelden'],
  'Idioma:': ['Language:', 'Idioma:', 'Langue :', 'Sprache:'],

  // Currency names
  'Soles (S/.)': ['Soles (S/.)', 'Soles (S/.)', 'Soles (S/.)', 'Soles (S/.)'],
  'Soles Peruanos': ['Peruvian Soles', 'Soles Peruanos', 'Sols Péruviens', 'Peruanische Soles'],
  'Dólares (USD)': ['US Dollars (USD)', 'Dólares (USD)', 'Dollars (USD)', 'US-Dollar (USD)'],
  'Euros (EUR)': ['Euros (EUR)', 'Euros (EUR)', 'Euros (EUR)', 'Euro (EUR)'],

  // Hero
  'Expediciones exclusivas y salidas diarias a Huacachina, Paracas y Nasca. Descubre la calidez del sur con Buganvilla Tours.': [
    'Exclusive expeditions and daily departures to Huacachina, Paracas, and Nasca. Discover the warmth of southern Peru with Buganvilla Tours.',
    'Expedições exclusivas e saídas diárias para Huacachina, Paracas e Nasca. Descubra a hospitalidade do sul com a Buganvilla Tours.',
    'Expéditions exclusives et départs quotidiens vers Huacachina, Paracas et Nasca. Découvrez la chaleur du sud avec Buganvilla Tours.',
    'Exklusive Expeditionen und tägliche Abfahrten nach Huacachina, Paracas und Nasca. Entdecken Sie den Süden Perus mit Buganvilla Tours.'
  ],
  'Planificar mi Salida': ['Plan My Trip', 'Planejar Minha Saída', 'Planifier Mon Départ', 'Meine Tour planen'],
  'Ver Experiencias UTV': ['View UTV Experiences', 'Ver Experiências UTV', 'Voir les Expériences UTV', 'UTV-Erlebnisse ansehen'],
  '01 / DUNAS': ['01 / DUNES', '01 / DUNAS', '01 / DUNES', '01 / DÜNEN'],
  '02 / RESERVA': ['02 / RESERVE', '02 / RESERVA', '02 / RÉSERVE', '02 / RESERVAT'],
  '03 / PAMPA': ['03 / PAMPA', '03 / PAMPA', '03 / PAMPA', '03 / PAMPA'],
  '04 / VALLE': ['04 / VALLEY', '04 / VALE', '04 / VALLÉE', '04 / TAL'],
  'UTV & Sandboarding': ['UTV & Sandboarding', 'UTV & Sandboarding', 'UTV & Sandboard', 'UTV & Sandboarding'],
  'Ballestas & Fauna': ['Ballestas & Wildlife', 'Ballestas & Fauna', 'Ballestas & Faune', 'Ballestas & Tierwelt'],
  'Sobrevuelo Líneas': ['Nazca Lines Flight', 'Sobrevoo Linhas', 'Survol des Lignes', 'Nazca-Rundflug'],
  'Ruta del Pisco': ['Pisco Route', 'Rota do Pisco', 'Route du Pisco', 'Pisco-Route'],

  // Planner
  'Planifica tu salida al sur': ['Plan your southern getaway', 'Planeje sua viagem ao sul', 'Planifiez votre départ au sud', 'Planen Sie Ihren Ausflug in den Süden'],
  'Destino, fecha y número de viajeros.': ['Destination, date, and number of travelers.', 'Destino, data e número de viajantes.', 'Destination, date et nombre de voyageurs.', 'Reiseziel, Datum und Teilnehmerzahl.'],
  'Destino': ['Destination', 'Destino', 'Destination', 'Reiseziel'],
  'Fecha Salida': ['Departure Date', 'Data de Saída', 'Date de Départ', 'Abreisedatum'],
  'Viajeros': ['Travelers', 'Viajantes', 'Voyageurs', 'Reisende'],
  'Ver opciones': ['See Options', 'Ver Opções', 'Voir les Options', 'Optionen ansehen'],
  'Todos los destinos de Ica': ['All Ica destinations', 'Todos os destinos de Ica', 'Toutes les destinations d’Ica', 'Alle Ziele in Ica'],
  'Huacachina (Dunas & UTV)': ['Huacachina (Dunes & UTV)', 'Huacachina (Dunas & UTV)', 'Huacachina (Dunes & UTV)', 'Huacachina (Dünen & UTV)'],
  'Paracas (Ballestas & Reserva)': ['Paracas (Ballestas & Reserve)', 'Paracas (Ballestas & Reserva)', 'Paracas (Ballestas & Réserve)', 'Paracas (Ballestas & Reservat)'],
  'Nasca (Sobrevuelo)': ['Nasca (Scenic Flight)', 'Nasca (Sobrevoo)', 'Nasca (Survol)', 'Nasca (Rundflug)'],
  'Ica (Ruta del Pisco & Cachiche)': ['Ica (Pisco Route & Cachiche)', 'Ica (Rota do Pisco & Cachiche)', 'Ica (Route du Pisco & Cachiche)', 'Ica (Pisco-Route & Cachiche)'],
  '1 viajero': ['1 traveler', '1 viajante', '1 voyageur', '1 Reisender'],
  '2 viajeros': ['2 travelers', '2 viajantes', '2 voyageurs', '2 Reisende'],
  '3 viajeros': ['3 travelers', '3 viajantes', '3 voyageurs', '3 Reisende'],
  '4 viajeros': ['4 travelers', '4 viajantes', '4 voyageurs', '4 Reisende'],
  '5 viajeros': ['5 travelers', '5 viajantes', '5 voyageurs', '5 Reisende'],
  '6+ viajeros': ['6+ travelers', '6+ viajantes', '6+ voyageurs', '6+ Reisende'],

  // 3-step strip
  'Elige el recorrido': ['Choose your route', 'Escolha o passeio', 'Choisissez votre circuit', 'Tour wählen'],
  'Huacachina, Islas Ballestas, Nasca o el valle vitivinícola de Ica.': [
    'Huacachina, Ballestas Islands, Nasca, or the Ica wine & pisco valley.',
    'Huacachina, Ilhas Ballestas, Nasca ou o vale vitivinícola de Ica.',
    'Huacachina, îles Ballestas, Nasca ou la vallée viticole d’Ica.',
    'Huacachina, Ballestas-Inseln, Nasca oder das Weintal von Ica.'
  ],
  'Define tu salida': ['Pick your schedule', 'Defina sua saída', 'Choisissez votre créneau', 'Abfahrtszeit festlegen'],
  'Indica fecha, cantidad de viajeros y turno en la mañana o sunset.': [
    'Select your date, group size, and morning or sunset departure.',
    'Informe data, número de viajantes e turno da manhã ou pôr do sol.',
    'Indiquez la date, le nombre de participants et le créneau matin ou coucher du soleil.',
    'Wählen Sie Datum, Personenanzahl sowie Vormittags- oder Sonnenuntergangstour.'
  ],
  'Reserva inmediata': ['Instant booking', 'Reserva imediata', 'Réservation immédiate', 'Sofortige Buchung'],
  'Confirmación con voucher digital, soporte y pago seguro garantizado.': [
    'Confirmation with digital voucher, support, and guaranteed secure payment.',
    'Confirmação com voucher digital, suporte e pagamento seguro garantido.',
    'Confirmation avec bon numérique, assistance et paiement sécurisé garanti.',
    'Bestätigung mit digitalem Voucher, Support und garantiert sicherer Zahlung.'
  ],

  // Manifesto & Stats
  'Nacimos en Ica hace más de dos décadas con el compromiso de crear vivencias auténticas y seguras. Cada piloto en las dunas de Huacachina, cada capitán en la bahía de Paracas y cada guía oficial comparte el orgullo por la riqueza natural, histórica y vitivinícola de nuestra tierra.': [
    'Founded in Ica over two decades ago with a commitment to creating authentic, safe experiences. Every dune driver in Huacachina, every boat captain in Paracas Bay, and every licensed guide shares pride in our region’s natural, historical, and winemaking heritage.',
    'Nascemos em Ica há mais de duas décadas com o compromisso de criar vivências autênticas e seguras. Cada piloto nas dunas de Huacachina, cada capitão na baía de Paracas e cada guia oficial compartilha o orgulho pela riqueza natural e histórica da nossa terra.',
    'Nés à Ica il y a plus de deux décennies, nous créons des expériences authentiques et sûres. Chaque pilote dans les dunes de Huacachina, chaque capitaine à Paracas et chaque guide officiel partage la fierté du patrimoine naturel et historique de notre région.',
    'Vor über zwei Jahrzehnten in Ica gegründet, stehen wir für authentische und sichere Erlebnisse. Jeder Fahrer in Huacachina, jeder Kapitän in Paracas und jeder zertifizierte Guide teilt den Stolz auf die Natur und Kultur unserer Region.'
  ],
  'Conocer Nuestros Programas': ['Explore Our Programs', 'Conhecer Nossos Programas', 'Découvrir Nos Programmes', 'Unsere Programme entdecken'],
  'Operador directo en Huacachina · Salidas diarias garantizadas': [
    'Direct operator in Huacachina · Guaranteed daily departures',
    'Operadora direta em Huacachina · Saídas diárias garantidas',
    'Opérateur direct à Huacachina · Départs quotidiens garantis',
    'Direktanbieter in Huacachina · Tägliche Abfahrten garantiert'
  ],
  'Año en que empezamos nuestras operaciones en Ica': [
    'Year we started our operations in Ica',
    'Ano em que iniciamos nossas operações em Ica',
    'Année de début de nos opérations à Ica',
    'Gründungsjahr unseres Betriebs in Ica'
  ],
  'Años de liderazgo ininterrumpido en turismo receptivo': [
    'Years of uninterrupted leadership in inbound tourism',
    'Anos de liderança contínua no turismo receptivo',
    'Années de leadership continu dans le tourisme réceptif',
    'Jahre ununterbrochener Erfahrung im Incoming-Tourismus'
  ],
  'Recorridos y paquetes exclusivos con salida diaria': [
    'Exclusive routes and packages departing daily',
    'Roteiros e pacotes exclusivos com saída diária',
    'Circuits et forfaits exclusifs avec départ quotidien',
    'Exklusive Touren und Pakete mit täglicher Abfahrt'
  ],
  'Flota propia con SOAT turístico y pilotos autorizados': [
    'Own fleet with tourist insurance and certified drivers',
    'Frota própria com seguro turístico e motoristas autorizados',
    'Flotte propre avec assurance touristique et pilotes agréés',
    'Eigene Flotte mit Touristenversicherung und lizenzierten Fahrern'
  ],

  // UTV Story
  'Huacachina · UTV & Tubulares Privados': [
    'Huacachina · Private UTVs & Dune Buggies',
    'Huacachina · UTVs & Buggies Privativos',
    'Huacachina · UTV & Buggies Privés',
    'Huacachina · Private UTVs & Dünenbuggys'
  ],
  'Duración': ['Duration', 'Duração', 'Durée', 'Dauer'],
  'Capacidad': ['Capacity', 'Capacidade', 'Capacité', 'Kapazität'],
  'Hasta 3 / vehículo': ['Up to 3 / vehicle', 'Até 3 / veículo', 'Jusqu’à 3 / véhicule', 'Bis zu 3 / Fahrzeug'],
  'Turnos': ['Departures', 'Horários', 'Départs', 'Abfahrten'],
  'Encuentro': ['Meetup', 'Encontro', 'Rencontre', 'Treffpunkt'],
  'Recepción en punto de encuentro en Huacachina. Recibes casco certificado, lentes antipolvo y charla de seguridad con el piloto.': [
    'Welcome at our Huacachina meeting point. You receive a certified helmet, dust goggles, and a safety briefing with your driver.',
    'Recepção no ponto de encontro em Huacachina. Você recebe capacete certificado, óculos de proteção e instruções de segurança.',
    'Accueil au point de rendez-vous à Huacachina. Remise du casque homologué, lunettes anti-poussière et briefing sécurité.',
    'Empfang am Treffpunkt in Huacachina. Sie erhalten einen geprüften Helm, Staubschutzbrille und eine Sicherheitseinweisung.'
  ],
  'Dunas': ['Dunes', 'Dunas', 'Dunes', 'Dünen'],
  'Aceleración y adrenalina sobre las dunas milenarias. Subidas empinadas y bajadas emocionantes en vehículos de alta suspensión.': [
    'Pure adrenaline across ancient giant dunes. Steep climbs and thrilling descents in high-suspension desert vehicles.',
    'Aceleração e adrenalina sobre dunas milenares. Subidas íngremes e descidas emocionantes em veículos de alta suspensão.',
    'Accélération et adrénaline sur les dunes millénaires. Montées raides et descentes palpitantes en véhicules tout-terrain.',
    'Adrenalin pur auf jahrtausendealten Dünen. Steile Auffahrten und rasante Abfahrten in geländegängigen Fahrzeugen.'
  ],
  'Mirador': ['Viewpoint', 'Mirante', 'Belvédère', 'Aussichtspunkt'],
  'Pausa panorámica en la cresta más alta para contemplar el oasis de Huacachina y los tonos dorados del sol poniente.': [
    'Panoramic stop on the highest ridge to admire the Huacachina oasis and the golden hues of the setting sun.',
    'Parada panorâmica na crista mais alta para contemplar o oásis de Huacachina e os tons dourados do pôr do sol.',
    'Pause panoramique sur la plus haute crête pour contempler l’oasis de Huacachina et les reflets dorés du coucher de soleil.',
    'Panoramastopp auf dem höchsten Dünenkamm mit Blick auf die Oase Huacachina und den goldenen Sonnenuntergang.'
  ],
  'Sandboard': ['Sandboarding', 'Sandboard', 'Sandboard', 'Sandboarding'],
  'Descensos en tabla sobre dunas vírgenes con cera e instrucción técnica incluida para principiantes y experimentados.': [
    'Board descents on pristine dunes with wax and technical coaching included for beginners and experienced riders.',
    'Descidas de prancha em dunas virgens com cera e instrução técnica inclusa para iniciantes e experientes.',
    'Descentes en planche sur des dunes vierges avec fart et initiation inclus pour débutants et confirmés.',
    'Abfahrten auf unberührten Dünen inklusive Wachs und Technik-Einweisung für Anfänger und Geübte.'
  ],
  '¿Listo para vivir la adrenalina en Huacachina?': [
    'Ready to experience the thrill of Huacachina?',
    'Pronto para viver a adrenalina em Huacachina?',
    'Prêt à vivre l’adrénaline à Huacachina ?',
    'Bereit für das Adrenalin in Huacachina?'
  ],
  'Reserva tu salida en UTV o Tubular con tarifa garantizada y confirmación inmediata.': [
    'Book your UTV or Dune Buggy ride with guaranteed rates and instant confirmation.',
    'Reserve seu passeio de UTV ou Buggy com tarifa garantida e confirmação imediata.',
    'Réservez votre sortie en UTV ou Buggy au tarif garanti avec confirmation immédiate.',
    'Buchen Sie Ihre UTV- oder Buggy-Tour zum garantierten Preis mit sofortiger Bestätigung.'
  ],
  'Reservar UTV Huacachina': ['Book Huacachina UTV', 'Reservar UTV Huacachina', 'Réserver UTV Huacachina', 'Huacachina UTV buchen'],
  'Viajeros de Buganvilla Tours': ['Buganvilla Tours Travelers', 'Viajantes da Buganvilla Tours', 'Voyageurs Buganvilla Tours', 'Reisende mit Buganvilla Tours'],

  // Institutional
  'Identidad Corporativa · 24 Años de Excelencia': [
    'Corporate Identity · 24 Years of Excellence',
    'Identidade Corporativa · 24 Anos de Excelência',
    'Identité d’Entreprise · 24 Ans d’Excellence',
    'Unternehmensidentität · 24 Jahre Exzellenz'
  ],
  'Nuestra Filosofía de Servicio': ['Our Service Philosophy', 'Nossa Filosofia de Serviço', 'Notre Philosophie de Service', 'Unsere Service-Philosophie'],
  'Más de dos décadas guiando viajeros del mundo entero por los tesoros naturales y arqueológicos del departamento de Ica.': [
    'Over two decades guiding travelers from around the world through the natural and archaeological treasures of Ica.',
    'Mais de duas décadas guiando viajantes do mundo inteiro pelos tesouros naturais e arqueológicos de Ica.',
    'Plus de deux décennies à guider des voyageurs du monde entier à travers les trésors naturels et archéologiques d’Ica.',
    'Seit über zwei Jahrzehnten führen wir Reisende aus aller Welt zu den Natur- und Kulturschätzen von Ica.'
  ],
  'Nuestra Misión': ['Our Mission', 'Nossa Missão', 'Notre Mission', 'Unsere Mission'],
  'Nuestra Visión': ['Our Vision', 'Nossa Visão', 'Notre Vision', 'Unsere Vision'],
  '— Declaración Institucional Oficial': ['— Official Institutional Statement', '— Declaração Institucional Oficial', '— Déclaration Institutionnelle Officielle', '— Offizielles Leitbild'],
  '— Rumbo Estratégico 2026': ['— Strategic Direction 2026', '— Rumo Estratégico 2026', '— Cap Stratégique 2026', '— Strategische Ausrichtung 2026'],
  'Compromiso & Seguridad': ['Commitment & Safety', 'Compromisso & Segurança', 'Engagement & Sécurité', 'Verantwortung & Sicherheit'],
  'Vehículos modernos con aire acondicionado, GPS y pólizas de seguro al 100%.': [
    'Modern air-conditioned vehicles with GPS tracking and full insurance coverage.',
    'Veículos modernos com ar-condicionado, GPS e seguro completo.',
    'Véhicules modernes climatisés avec GPS et assurance complète.',
    'Moderne klimatisierte Fahrzeuge mit GPS und vollständigem Versicherungsschutz.'
  ],
  'Hospitalidad Iqueña': ['Ica Hospitality', 'Hospitalidade Iquenha', 'Hospitalité d’Ica', 'Gastfreundschaft aus Ica'],
  'Trato cálido, guías oficiales de turismo registrados y pasión por nuestras raíces.': [
    'Warm service, officially licensed tour guides, and passion for our local roots.',
    'Atendimento acolhedor, guias oficiais registrados e paixão pelas nossas raízes.',
    'Accueil chaleureux, guides officiels agréés et passion pour nos racines.',
    'Herzlicher Service, offiziell lizenzierte Reiseleiter und Liebe zu unserer Region.'
  ],
  'Sostenibilidad Ambiental': ['Environmental Sustainability', 'Sustentabilidade Ambiental', 'Durabilité Environnementale', 'Umweltschutz & Nachhaltigkeit'],
  'Respeto irrestricto por las dunas, la Reserva de Paracas y los geoglifos de Nasca.': [
    'Strict respect for the dunes, Paracas National Reserve, and the Nazca geoglyphs.',
    'Respeito total às dunas, à Reserva de Paracas e aos geoglifos de Nasca.',
    'Respect absolu des dunes, de la Réserve de Paracas et des géoglyphes de Nasca.',
    'Strikter Respekt vor den Dünen, dem Paracas-Reservat und den Nazca-Geoglyphen.'
  ],
  '24 Años de Confianza': ['24 Years of Trust', '24 Anos de Confiança', '24 Ans de Confiance', '24 Jahre Vertrauen'],
  'Respaldados por más de 50,000 viajeros felices y agencias aliadas de Lima y el mundo.': [
    'Backed by over 50,000 happy travelers and partner agencies from Lima and worldwide.',
    'Apoiados por mais de 50.000 viajantes satisfeitos e agências parceiras.',
    'Soutenus par plus de 50 000 voyageurs ravis et agences partenaires.',
    'Empfohlen von über 50.000 zufriedenen Reisenden und Partneragenturen weltweit.'
  ],

  // Destinations & Packages headers
  'Región Ica · Joyas del Sur': ['Ica Region · Jewels of the South', 'Região Ica · Joias do Sul', 'Région d’Ica · Joyaux du Sud', 'Region Ica · Juwelen des Südens'],
  'Destinos que Enamoran': ['Unforgettable Destinations', 'Destinos Encantadores', 'Destinations Inoubliables', 'Unvergessliche Reiseziele'],
  'Descubre los rincones más impactantes del sur del Perú: oasis, acantilados marinos, geoglifos y pueblos místicos.': [
    'Discover southern Peru’s most breathtaking spots: desert oasis, sea cliffs, ancient geoglyphs, and mystical villages.',
    'Descubra os cenários mais impressionantes do sul do Peru: oásis, falésias marinhas, geoglifos e povoados místicos.',
    'Découvrez les lieux les plus spectaculaires du sud du Pérou : oasis, falaises marines, géoglyphes et villages mystiques.',
    'Entdecken Sie die beeindruckendsten Orte Südperus: Wüstenoase, Steilküsten, Geoglyphen und mystische Dörfer.'
  ],
  'Explorar paquetes →': ['Explore packages →', 'Explorar pacotes →', 'Explorer les forfaits →', 'Pakete entdecken →'],
  'Tarifas Oficiales · En Soles Peruanos': ['Official Rates · Multi-Currency', 'Tarifas Oficiais · Multimoda', 'Tarifs Officiels · Multi-devises', 'Offizielle Preise · Mehrwährung'],
  'Paquetes Turísticos Destacados': ['Featured Tour Packages', 'Pacotes Turísticos em Destaque', 'Forfaits Touristiques Vedettes', 'Ausgewählte Reisepakete'],
  'Precios por persona en Soles (S/.) con todos los impuestos y traslados incluidos. Puedes reservar y pagar al instante por Yape o tarjeta.': [
    'Prices per person with taxes and transfers included. Book and pay instantly with Yape, card, or PayPal.',
    'Preços por pessoa com impostos e traslados inclusos. Reserve e pague na hora com Yape, cartão ou PayPal.',
    'Tarifs par personne taxes et transferts inclus. Réservez et payez instantanément par carte ou PayPal.',
    'Preise pro Person inklusive Steuern und Transfers. Sofortige Buchung und Zahlung per Karte oder PayPal.'
  ],
  'Todos los Tours': ['All Tours', 'Todos os Passeios', 'Tous les Circuits', 'Alle Touren'],
  'Aventura & Desierto': ['Adventure & Desert', 'Aventura & Deserto', 'Aventure & Désert', 'Abenteuer & Wüste'],
  'Naturaleza & Mar': ['Nature & Sea', 'Natureza & Mar', 'Nature & Mer', 'Natur & Meer'],
  'Cultura & Misticismo': ['Culture & Heritage', 'Cultura & Misticismo', 'Culture & Histoire', 'Kultur & Geschichte'],
  'Salidas Diarias': ['Daily Departures', 'Saídas Diárias', 'Départs Quotidiens', 'Tägliche Abfahrten'],
  'Tarifa por persona': ['Rate per person', 'Tarifa por pessoa', 'Tarif par personne', 'Preis pro Person'],
  'Reservar': ['Book Now', 'Reservar', 'Réserver', 'Jetzt buchen'],

  // Gallery & FAQ
  'Fotografía Real · Ica y Paracas': ['Real Photography · Ica & Paracas', 'Fotografia Real · Ica e Paracas', 'Photos Réelles · Ica & Paracas', 'Echte Aufnahmen · Ica & Paracas'],
  'Postales de Nuestras Rutas': ['Postcards from Our Routes', 'Cartões-Postais das Rotas', 'Cartes Postales de Nos Circuits', 'Postkarten unserer Touren'],
  'Momentos capturados durante nuestras expediciones por el desierto, la costa y los viñedos iqueños.': [
    'Moments captured during our expeditions across the desert, coast, and Ica vineyards.',
    'Momentos registrados durante nossas expedições pelo deserto, litoral e vinhedos de Ica.',
    'Instants capturés lors de nos expéditions entre désert, côte et vignobles d’Ica.',
    'Momente unserer Expeditionen durch Wüste, Küste und Weinberge von Ica.'
  ],
  'Sunset en el Oasis de Huacachina': ['Sunset at Huacachina Oasis', 'Pôr do sol no Oásis de Huacachina', 'Coucher de soleil à Huacachina', 'Sonnenuntergang in Huacachina'],
  'Lobos marinos en Islas Ballestas': ['Sea lions at Ballestas Islands', 'Leões-marinhos nas Ilhas Ballestas', 'Otarie aux îles Ballestas', 'Seelöwen auf den Ballestas-Inseln'],
  'Barricas de roble y cata de Pisco': ['Oak barrels & Pisco tasting', 'Barris de carvalho e degustação de Pisco', 'Fûts de chêne et dégustation de Pisco', 'Eichenfässer & Pisco-Verkostung'],
  'Tubulares en dunas gigantes': ['Buggies on giant dunes', 'Buggies nas dunas gigantes', 'Buggies sur les dunes géantes', 'Buggys auf riesigen Dünen'],
  'Playa Roja · Reserva de Paracas': ['Red Beach · Paracas Reserve', 'Praia Vermelha · Reserva de Paracas', 'Plage Rouge · Réserve de Paracas', 'Roter Strand · Paracas-Reservat'],
  'Sobrevuelo Líneas de Nasca': ['Nazca Lines Flight', 'Sobrevoo Linhas de Nasca', 'Survol des Lignes de Nasca', 'Nazca-Linien Rundflug'],
  'Resuelve tus Dudas': ['Answers & Info', 'Tire suas Dúvidas', 'Questions Fréquentes', 'Häufige Fragen'],
  'Preguntas Frecuentes': ['Frequently Asked Questions', 'Perguntas Frequentes', 'Foire Aux Questions', 'Häufig gestellte Fragen'],
  'Todo lo que necesitas saber antes de iniciar tu aventura con Buganvilla Tours.': [
    'Everything you need to know before starting your adventure with Buganvilla Tours.',
    'Tudo o que você precisa saber antes de iniciar sua aventura com a Buganvilla Tours.',
    'Tout ce qu’il faut savoir avant de commencer votre aventure avec Buganvilla Tours.',
    'Alles, was Sie vor Beginn Ihres Abenteuers mit Buganvilla Tours wissen müssen.'
  ],
  '¿Puedo pagar mi reserva mediante Yape?': [
    'Can I pay for my booking with Yape?',
    'Posso pagar minha reserva com Yape?',
    'Puis-je payer ma réservation avec Yape ?',
    'Kann ich meine Buchung mit Yape bezahlen?'
  ],
  '¿A qué hora inician los tours en Huacachina y Paracas?': [
    'What time do Huacachina and Paracas tours start?',
    'A que horas começam os passeios em Huacachina e Paracas?',
    'À quelle heure commencent les circuits à Huacachina et Paracas ?',
    'Wann beginnen die Touren in Huacachina und Paracas?'
  ],
  '¿Qué debo llevar para el tour en el desierto?': [
    'What should I bring for the desert tour?',
    'O que devo levar para o passeio no deserto?',
    'Que dois-je emporter pour l’excursion dans le désert ?',
    'Was sollte ich für die Wüstentour mitnehmen?'
  ],
  '¿Los paquetes incluyen recogida en hotel o terminal de bus?': [
    'Do packages include hotel or bus terminal pickup?',
    'Os pacotes incluem embarque no hotel ou rodoviária?',
    'Les forfaits incluent-ils la prise en charge à l’hôtel ou au terminal ?',
    'Ist die Abholung vom Hotel oder Busbahnhof inklusive?'
  ],

  // Contact & Footer
  'Atención 24/7 · Ica Perú': ['24/7 Support · Ica, Peru', 'Atendimento 24/7 · Ica, Peru', 'Assistance 24/7 · Ica, Pérou', '24/7-Support · Ica, Peru'],
  'Estamos para Ayudarte': ['We Are Here to Help', 'Estamos Aqui para Ajudar', 'Nous Sommes Là pour Vous Aider', 'Wir sind für Sie da'],
  '¿Deseas un paquete a medida, salidas privadas o coordinación para grupos corporativos? Escríbenos directamente.': [
    'Looking for a custom itinerary, private departure, or group coordination? Write to us directly.',
    'Deseja um pacote personalizado, saída privativa ou grupos corporativos? Fale conosco.',
    'Vous souhaitez un circuit sur mesure, un départ privé ou un groupe ? Écrivez-nous directement.',
    'Wünschen Sie ein individuelles Paket, eine Privattour oder Gruppenbuchung? Schreiben Sie uns direkt.'
  ],
  'Oficina Principal': ['Main Office', 'Escritório Principal', 'Bureau Principal', 'Hauptbüro'],
  'Teléfono Oficial': ['Official Phone', 'Telefone Oficial', 'Téléphone Officiel', 'Offizielles Telefon'],
  'Correo de Reservas': ['Reservations Email', 'E-mail de Reservas', 'E-mail Réservations', 'Reservierungs-E-Mail'],
  'Envíanos un Mensaje': ['Send Us a Message', 'Envie uma Mensagem', 'Envoyez-nous un Message', 'Senden Sie uns eine Nachricht'],
  'Nombre Completo': ['Full Name', 'Nome Completo', 'Nom Complet', 'Vollständiger Name'],
  'Correo Electrónico': ['Email Address', 'E-mail', 'Adresse E-mail', 'E-Mail-Adresse'],
  'Teléfono de Contacto': ['Contact Phone', 'Telefone de Contato', 'Téléphone de Contact', 'Kontakttelefon'],
  'Tour de Interés y Mensaje': ['Tour of Interest & Message', 'Passeio de Interesse e Mensagem', 'Circuit Souhaité et Message', 'Gewünschte Tour & Nachricht'],
  'Enviar Solicitud': ['Send Request', 'Enviar Solicitação', 'Envoyer la Demande', 'Anfrage senden'],
  'Destinos Ica': ['Ica Destinations', 'Destinos Ica', 'Destinations Ica', 'Reiseziele Ica'],
  'Enlaces Rápidos': ['Quick Links', 'Links Rápidos', 'Liens Rapides', 'Schnelllinks'],
  'Pagos Seguros': ['Secure Payments', 'Pagamentos Seguros', 'Paiements Sécurisés', 'Sichere Zahlung'],
  'Aceptamos moneda nacional en Soles (S/.):': ['We accept PEN, USD & EUR:', 'Aceitamos PEN, USD e EUR:', 'Nous acceptons PEN, USD et EUR :', 'Wir akzeptieren PEN, USD & EUR:'],
  'Autorizado por DIRCETUR Ica & MINCETUR': ['Licensed by DIRCETUR Ica & MINCETUR', 'Autorizado pela DIRCETUR Ica & MINCETUR', 'Agréé par DIRCETUR Ica & MINCETUR', 'Lizenziert durch DIRCETUR Ica & MINCETUR'],
  'Misión & Visión': ['Mission & Vision', 'Missão & Visão', 'Mission & Vision', 'Mission & Vision'],
  'Portal de Clientes': ['Client Portal', 'Portal do Cliente', 'Portail Client', 'Kundenportal'],

  // Auth & Client Portal & Modals
  'Bienvenido a Buganvilla Tours': ['Welcome to Buganvilla Tours', 'Bem-vindo à Buganvilla Tours', 'Bienvenue chez Buganvilla Tours', 'Willkommen bei Buganvilla Tours'],
  'Ingresa a tu cuenta para gestionar reservas o tours.': ['Sign in to manage your bookings or tours.', 'Entre na sua conta para gerenciar reservas.', 'Connectez-vous pour gérer vos réservations.', 'Melden Sie sich an, um Ihre Buchungen zu verwalten.'],
  'Iniciar Sesión': ['Sign In', 'Entrar', 'Se Connecter', 'Anmelden'],
  'Crear Cuenta': ['Create Account', 'Criar Conta', 'Créer un Compte', 'Konto erstellen'],
  'Contraseña': ['Password', 'Senha', 'Mot de Passe', 'Passwort'],
  '¿Olvidaste tu contraseña?': ['Forgot your password?', 'Esqueceu sua senha?', 'Mot de passe oublié ?', 'Passwort vergessen?'],
  'Ingresar al Portal': ['Sign In to Portal', 'Entrar no Portal', 'Accéder au Portail', 'Zum Portal anmelden'],
  'Crear Mi Cuenta': ['Create My Account', 'Criar Minha Conta', 'Créer Mon Compte', 'Mein Konto erstellen'],
  '← Volver al Inicio': ['← Back to Home', '← Voltar ao Início', '← Retour à l’Accueil', '← Zurück zur Startseite'],
  'Mis Reservas': ['My Bookings', 'Minhas Reservas', 'Mes Réservations', 'Meine Buchungen'],
  'Mi Perfil': ['My Profile', 'Meu Perfil', 'Mon Profil', 'Mein Profil'],
  'Próximo Viaje': ['Upcoming Trip', 'Próxima Viagem', 'Prochain Voyage', 'Nächste Reise'],
  'Tours Realizados': ['Completed Tours', 'Passeios Realizados', 'Circuits Effectués', 'Abgeschlossene Touren'],
  'Tus Reservas Registradas': ['Your Registered Bookings', 'Suas Reservas Registradas', 'Vos Réservations Enregistrées', 'Ihre gebuchten Touren'],
  'Código': ['Code', 'Código', 'Code', 'Code'],
  'Paquete Turístico': ['Tour Package', 'Pacote Turístico', 'Forfait Touristique', 'Reisepaket'],
  'Fecha': ['Date', 'Data', 'Date', 'Datum'],
  'Opciones': ['Actions', 'Opções', 'Actions', 'Optionen'],
  'Editar': ['Edit', 'Editar', 'Modifier', 'Bearbeiten'],
  'Cancelar': ['Cancel', 'Cancelar', 'Annuler', 'Stornieren'],
  'Eliminar': ['Delete', 'Excluir', 'Supprimer', 'Löschen'],
  'Confirmada': ['Confirmed', 'Confirmada', 'Confirmée', 'Bestätigt'],
  'Pendiente': ['Pending', 'Pendente', 'En attente', 'Ausstehend'],
  'Completada': ['Completed', 'Concluída', 'Terminée', 'Abgeschlossen'],
  'Cancelada': ['Cancelled', 'Cancelada', 'Annulée', 'Storniert'],
  'Finalizada': ['Completed', 'Finalizada', 'Terminée', 'Beendet'],
  'Guardar Cambios': ['Save Changes', 'Salvar Alterações', 'Enregistrer', 'Änderungen speichern'],
  'Guardar Cambios del Perfil': ['Save Profile Changes', 'Salvar Perfil', 'Enregistrer le Profil', 'Profil speichern'],
  'Configuración de Perfil': ['Profile Settings', 'Configurações do Perfil', 'Paramètres du Profil', 'Profileinstellungen'],
  'Modo de Vista': ['Display Mode', 'Modo de Visualização', 'Mode d’Affichage', 'Anzeigemodus'],
  'Vista Blanca (Clara)': ['Light View', 'Modo Claro', 'Mode Clair', 'Heller Modus'],
  'Vista Negra (Oscura)': ['Dark View', 'Modo Escuro', 'Mode Sombre', 'Dunkler Modus'],
  'Reservar Experiencia': ['Book Experience', 'Reservar Experiência', 'Réserver l’Expérience', 'Erlebnis buchen'],
  'Vaciar mi selección': ['Clear my list', 'Limpar minha seleção', 'Vider ma sélection', 'Auswahl leeren'],
  'Total Estimado:': ['Estimated Total:', 'Total Estimado:', 'Total Estimé :', 'Geschätzte Summe:'],
  'Código de Seguridad de Yape (3 dígitos):': [
    'Yape Security Code (3 digits):',
    'Código de Segurança do Yape (3 dígitos):',
    'Code de Sécurité Yape (3 chiffres) :',
    'Yape-Sicherheitscode (3 Ziffern):'
  ],
  'Ingresa el código de seguridad de 3 dígitos que muestra Yape al confirmar tu yapeo.': [
    'Enter the 3-digit security code shown by Yape when confirming your payment.',
    'Digite o código de segurança de 3 dígitos exibido no Yape ao confirmar seu pagamento.',
    'Saisissez le code de sécurité à 3 chiffres affiché par Yape lors de la confirmation.',
    'Geben Sie den 3-stelligen Sicherheitscode ein, der bei der Yape-Bestätigung angezeigt wird.'
  ],
  'Validar Pago con Yape': ['Confirm Yape Payment', 'Validar Pagamento com Yape', 'Valider le Paiement Yape', 'Yape-Zahlung bestätigen'],
  'Resumen Operativo': ['Operations Overview', 'Resumo Operacional', 'Aperçu Opérationnel', 'Betriebsübersicht'],
  'Reservas': ['Bookings', 'Reservas', 'Réservations', 'Buchungen'],
  'Paquetes y Precios': ['Packages & Pricing', 'Pacotes e Preços', 'Forfaits et Tarifs', 'Pakete & Preise'],
  'Usuarios y Consultas': ['Users & Inquiries', 'Usuários e Mensagens', 'Utilisateurs et Messages', 'Benutzer & Anfragen'],
  'Ver Página Pública': ['View Public Site', 'Ver Site Público', 'Voir le Site Public', 'Öffentliche Seite ansehen']
};

const TEXT_LOOKUP = {};
Object.entries(RAW_DICT).forEach(([esKey, arr]) => {
  TEXT_LOOKUP[esKey] = { es: esKey, en: arr[0], pt: arr[1], fr: arr[2], de: arr[3] };
});

// Dynamic packages translation by ID (1..8)
const PACKAGES_I18N = {
  1: {
    en: {
      name: 'Huacachina Adventure: Dune Buggies & Sandboarding',
      duration: 'Half Day (2.5 hrs)',
      description: 'Pure adrenaline in 4x4 dune buggies over giant dunes and guided sunset sandboarding at the Oasis of the Americas.',
      highlights: ['Buggies with DIRCETUR-certified drivers', 'Professional boards for sandboarding', 'Panoramic sunset photo stop in the desert']
    },
    pt: {
      name: 'Aventura em Huacachina: Buggies & Sandboarding',
      duration: 'Meio Dia (2.5 hrs)',
      description: 'Adrenalina pura em buggies pelas dunas gigantes e prática guiada de sandboard ao pôr do sol no oásis.',
      highlights: ['Buggies com motorista certificado', 'Pranchas profissionais de sandboard', 'Parada panorâmica para fotos do pôr do sol']
    },
    fr: {
      name: 'Aventure à Huacachina : Buggy & Sandboard',
      duration: 'Demi-journée (2h30)',
      description: 'Adrénaline pure en buggy 4x4 dans les dunes géantes et sandboard guidé au coucher du soleil sur l’oasis.',
      highlights: ['Buggies avec chauffeurs certifiés DIRCETUR', 'Planches professionnelles de sandboard', 'Arrêt photo panoramique au coucher du soleil']
    },
    de: {
      name: 'Abenteuer Huacachina: Dünenbuggy & Sandboarding',
      duration: 'Halbtägig (2,5 Std.)',
      description: 'Adrenalin pur in 4x4-Dünenbuggys über riesige Sanddünen und geführtes Sandboarding bei Sonnenuntergang.',
      highlights: ['Buggys mit lizenzierten Fahrern', 'Professionelle Sandboards', 'Panoramastopp für Sonnenuntergangsfotos']
    }
  },
  2: {
    en: {
      name: 'Ballestas Islands & Paracas National Reserve',
      duration: 'Full Day (8 hrs)',
      description: 'Marine speedboat excursion to spot sea lions, Humboldt penguins, and El Candelabro geoglyph, plus dramatic red beaches.',
      highlights: ['Modern speedboat with life jackets', 'Sea lions, penguins, and guano seabirds', 'Overland tour of Paracas National Reserve']
    },
    pt: {
      name: 'Ilhas Ballestas & Reserva Nacional de Paracas',
      duration: 'Dia Inteiro (8 hrs)',
      description: 'Passeio de lancha às ilhas para observar leões-marinhos, pinguins e o Candelabro, além das praias vermelhas.',
      highlights: ['Lancha moderna com coletes salva-vidas', 'Avistamento de leões-marinhos e aves', 'Roteiro terrestre pela Reserva de Paracas']
    },
    fr: {
      name: 'Îles Ballestas & Réserve Nationale de Paracas',
      duration: 'Journée Complète (8h)',
      description: 'Excursion en vedette vers les îles pour observer lions de mer, manchots et le Candélabre, plus les plages rouges.',
      highlights: ['Vedette moderne avec gilets de sauvetage', 'Observation de lions de mer et oiseaux marins', 'Circuit terrestre dans la Réserve de Paracas']
    },
    de: {
      name: 'Ballestas-Inseln & Nationalreservat Paracas',
      duration: 'Ganztagestour (8 Std.)',
      description: 'Bootstour zu den Inseln mit Seelöwen, Humboldt-Pinguinen und dem Kandelaber-Geoglyphen sowie roten Stränden.',
      highlights: ['Modernes Schnellboot mit Rettungswesten', 'Seelöwen, Pinguine und Meeresvögel', 'Landtour durch das Nationalreservat Paracas']
    }
  },
  3: {
    en: {
      name: 'Classic Scenic Flight over the Enigmatic Nazca Lines',
      duration: 'Full Day (10 hrs)',
      description: 'Aerial view of the mysterious ancient geoglyphs (Hummingbird, Monkey, Astronaut, Spider) aboard Cessna planes with window seats.',
      highlights: ['Cessna aircraft with individual window seats', 'Experienced bilingual pilots', 'Official scenic flight certificate']
    },
    pt: {
      name: 'Sobrevoo Clássico às Enigmáticas Linhas de Nasca',
      duration: 'Dia Inteiro (10 hrs)',
      description: 'Vista aérea dos misteriosos geoglifos milenares (Beija-flor, Macaco, Astronauta) em aviões Cessna com janela individual.',
      highlights: ['Aviões Cessna com janela individual', 'Pilotos bilíngues experientes', 'Certificado oficial de sobrevoo']
    },
    fr: {
      name: 'Survol Classique des Énigmatiques Lignes de Nasca',
      duration: 'Journée Complète (10h)',
      description: 'Vue aérienne des mystérieux géoglyphes millénaires (Colibri, Singe, Astronaute) en Cessna avec hublot individuel.',
      highlights: ['Avion Cessna avec hublot individuel', 'Pilotes bilingues expérimentés', 'Certificat officiel de survol']
    },
    de: {
      name: 'Klassischer Rundflug über die Nazca-Linien',
      duration: 'Ganztagestour (10 Std.)',
      description: 'Luftaufnahme der geheimnisvollen Geoglyphen (Kolibri, Affe, Astronaut) im Cessna-Flugzeug mit Fensterplatz.',
      highlights: ['Cessna-Flugzeuge mit eigenem Fensterplatz', 'Zweisprachige erfahrene Piloten', 'Offizielles Flugzertifikat']
    }
  },
  4: {
    en: {
      name: 'Exclusive Luxury Glamping in Huacachina Dunes',
      duration: '2 Days / 1 Night',
      description: 'Luxury desert camp under the starry Ica sky featuring a private dome, bonfire, and gourmet BBQ dinner.',
      highlights: ['Luxury private dome with plush bed', 'Gourmet BBQ dinner with Ica wine pairing', 'Sunrise breakfast buffet in the dunes']
    },
    pt: {
      name: 'Glamping Exclusivo nas Dunas de Huacachina',
      duration: '2 Dias / 1 Noite',
      description: 'Acampamento de luxo sob o céu estrelado do deserto com domo privativo, fogueira e jantar gourmet.',
      highlights: ['Domo privativo confortável e iluminado', 'Jantar com harmonização de vinhos de Ica', 'Café da manhã ao amanhecer nas dunas']
    },
    fr: {
      name: 'Glamping Exclusif dans les Dunes de Huacachina',
      duration: '2 Jours / 1 Nuit',
      description: 'Campement de luxe sous le ciel étoilé du désert avec dôme privé, feu de camp et dîner grillade gourmet.',
      highlights: ['Dôme privé de luxe tout confort', 'Dîner grillade avec vin et pisco d’Ica', 'Petit-déjeuner au lever du soleil dans les dunes']
    },
    de: {
      name: 'Exklusives Luxus-Glamping in den Dünen von Huacachina',
      duration: '2 Tage / 1 Nacht',
      description: 'Luxus-Wüstencamp unterm Sternenhimmel von Ica mit privatem Dome-Zelt, Lagerfeuer und Gourmet-Abendessen.',
      highlights: ['Privater Luxus-Dome mit komfortablem Bett', 'Gourmet-Dinner mit Weinen aus Ica', 'Frühstück bei Sonnenaufgang in den Dünen']
    }
  },
  5: {
    en: {
      name: 'Pisco Route & Traditional Ica Wineries',
      duration: '1 Day (5 hrs)',
      description: 'Traditional vineyard tour across Ica Valley with guided tastings of Quebranta & Italia Piscos and colonial copper stills.',
      highlights: ['Guided tasting of award-winning piscos & wines', 'History of traditional Ica distillation', 'Traditional country Creole lunch option']
    },
    pt: {
      name: 'Rota do Pisco & Vinícolas Tradicionais de Ica',
      duration: '1 Dia (5 hrs)',
      description: 'Roteiro vitivinícola tradicional pelo Vale de Ica com degustação guiada de piscos e vinhos premiados.',
      highlights: ['Degustação guiada de piscos e vinhos', 'História da destilação tradicional em Ica', 'Almoço típico campestre criollo']
    },
    fr: {
      name: 'Route du Pisco & Domaines Viticoles d’Ica',
      duration: '1 Jour (5h)',
      description: 'Circuit viticole traditionnel dans la vallée d’Ica avec dégustation commentée de piscos et alambics coloniaux.',
      highlights: ['Dégustation de piscos et vins primés', 'Histoire de la distillation traditionnelle', 'Option déjeuner champêtre traditionnel']
    },
    de: {
      name: 'Pisco-Route & Traditionelle Weingüter in Ica',
      duration: '1 Tag (5 Std.)',
      description: 'Traditionelle Weintour durch das Tal von Ica mit geführter Verkostung preisgekrönter Piscos und Weine.',
      highlights: ['Geführte Verkostung von Piscos & Weinen', 'Geschichte der Destillation in Ica', 'Traditionelles kreolisches Mittagessen']
    }
  },
  6: {
    en: {
      name: '4x4 Expedition to Canyon of the Lost (Ocucaje)',
      duration: 'Full Day (8 hrs)',
      description: 'Off-road desert adventure to an ancient canyon in Ocucaje featuring marine fossils and dramatic desert gorges.',
      highlights: ['4x4 SUVs equipped for deep desert', 'Guided trek along the canyon floor', 'Certified paleontology guide']
    },
    pt: {
      name: 'Expedição 4x4 ao Cânion dos Perdidos',
      duration: 'Dia Inteiro (8 hrs)',
      description: 'Aventura off-road até o cânion milenar no deserto de Ocucaje com fósseis marinhos e paisagens únicas.',
      highlights: ['Veículos 4x4 equipados para deserto', 'Trilha moderada pelo fundo do cânion', 'Guia certificado']
    },
    fr: {
      name: 'Expédition 4x4 au Canyon des Perdus',
      duration: 'Journée Complète (8h)',
      description: 'Aventure tout-terrain vers un canyon millénaire dans le désert d’Ocucaje aux fossiles marins uniques.',
      highlights: ['Véhicules 4x4 équipés pour le désert', 'Randonnée guidée au fond du canyon', 'Guide paléontologique certifié']
    },
    de: {
      name: '4x4-Expedition zum Canyon der Verlorenen',
      duration: 'Ganztagestour (8 Std.)',
      description: 'Offroad-Abenteuer in die jahrtausendealte Schlucht in Ocucaje mit Meeresfossilien und eindrucksvollen Klüften.',
      highlights: ['Geländewagen für die tiefe Wüste', 'Geführte Wanderung durch den Canyon', 'Zertifizierter Guide']
    }
  },
  7: {
    en: {
      name: 'Mystical Cachiche: Witches Village & 7-Headed Palm',
      duration: 'Half Day (3.5 hrs)',
      description: 'Visit the legendary village of Cachiche Witches, the 7-Headed Palm Tree, Lord of Luren Sanctuary, and traditional tejas sweets.',
      highlights: ['Monument to the Witch of Cachiche', 'Enigmatic 7-Headed Palm legend', 'Traditional Ica chocolate tejas tasting']
    },
    pt: {
      name: 'Cachiche Místico: Bruxas, Palmeira de 7 Cabeças & Luren',
      duration: 'Meio Dia (3.5 hrs)',
      description: 'Visita ao lendário povoado de Cachiche, a Palmeira das 7 Cabeças, Santuário de Luren e doces típicos.',
      highlights: ['Monumento das Bruxas de Cachiche', 'Lenda da Palmeira das 7 Cabeças', 'Degustação de tejas tradicionais de Ica']
    },
    fr: {
      name: 'Cachiche Mystique : Sorcières & Palmier à 7 Têtes',
      duration: 'Demi-journée (3h30)',
      description: 'Visite du village légendaire de Cachiche, du Palmier à 7 Têtes, du Sanctuaire de Luren et dégustation de douceurs.',
      highlights: ['Monument de la Sorcière de Cachiche', 'Légende du Palmier à 7 Têtes', 'Dégustation de tejas traditionnelles d’Ica']
    },
    de: {
      name: 'Mystisches Cachiche: Hexendorf & 7-köpfige Palme',
      duration: 'Halbtägig (3,5 Std.)',
      description: 'Besuch des legendären Dorfes Cachiche, der 7-köpfigen Palme, der Luren-Kirche und Verkostung typischer Tejas.',
      highlights: ['Denkmal in Cachiche', 'Legende der 7-köpfigen Palme', 'Verkostung traditioneller Ica-Süßigkeiten']
    }
  },
  8: {
    en: {
      name: 'Secret Beaches of Paracas: La Mina & Red Beach',
      duration: 'Full Day (7 hrs)',
      description: 'Coastal tour of the most scenic bays inside Paracas Reserve with free time to swim in crystal-clear waters.',
      highlights: ['Free swim time at La Mina & Raspón', 'Panoramic Red Beach viewpoint', 'Air-conditioned transport & reserve tickets']
    },
    pt: {
      name: 'Praias Secretas de Paracas: La Mina & Praia Vermelha',
      duration: 'Dia Inteiro (7 hrs)',
      description: 'Passeio costeiro pelas baías mais bonitas de Paracas com tempo livre para banho em águas cristalinas.',
      highlights: ['Tempo livre na Praia La Mina & Raspón', 'Mirante da Praia Vermelha', 'Transporte com ar-condicionado e ingressos']
    },
    fr: {
      name: 'Plages Secrètes de Paracas : La Mina & Plage Rouge',
      duration: 'Journée Complète (7h)',
      description: 'Circuit côtier dans les plus belles baies de Paracas avec temps libre pour nager dans des eaux cristallines.',
      highlights: ['Baignade à La Mina et Raspón', 'Belvédère de la Plage Rouge', 'Transport climatisé et billets inclus']
    },
    de: {
      name: 'Geheime Strände von Paracas: La Mina & Roter Strand',
      duration: 'Ganztagestour (7 Std.)',
      description: 'Küstentour zu den schönsten Buchten des Paracas-Reservats mit Freizeit zum Schwimmen im klaren Wasser.',
      highlights: ['Badezeit an Playa La Mina & Raspón', 'Aussichtspunkt Roter Strand', 'Klimatisierter Transfer & Eintrittskarten']
    }
  }
};

const DESTINATIONS_I18N = {
  huacachina: {
    en: { name: 'Huacachina Oasis', tag: 'Ica · Desert', description: 'The only natural desert oasis in the Americas, perfect for dune buggies and sandboarding.' },
    pt: { name: 'Oásis de Huacachina', tag: 'Ica · Deserto', description: 'O único oásis natural das Américas entre dunas douradas, ideal para buggies e sandboard.' },
    fr: { name: 'Oasis de Huacachina', tag: 'Ica · Désert', description: 'La seule oasis naturelle des Amériques entourée de dunes dorées, idéale pour le buggy et le sandboard.' },
    de: { name: 'Oase Huacachina', tag: 'Ica · Wüste', description: 'Die einzige natürliche Wüstenoase Amerikas zwischen goldenen Dünen – ideal für Buggys und Sandboarding.' }
  },
  paracas: {
    en: { name: 'Ballestas Islands & Paracas', tag: 'Pisco · Pacific Ocean', description: 'Speedboat ride to spot sea lions, Humboldt penguins, and coastal seabirds.' },
    pt: { name: 'Ilhas Ballestas & Paracas', tag: 'Pisco · Oceano Pacífico', description: 'Passeio de lancha para observar leões-marinhos, pinguins e aves costeiras.' },
    fr: { name: 'Îles Ballestas & Paracas', tag: 'Pisco · Océan Pacifique', description: 'Navigation en vedette pour observer lions de mer, manchots de Humboldt et oiseaux marins.' },
    de: { name: 'Ballestas-Inseln & Paracas', tag: 'Pisco · Pazifik', description: 'Bootsfahrt zur Beobachtung von Seelöwen, Humboldt-Pinguinen und Küstenvögeln.' }
  },
  cachiche: {
    en: { name: 'Witches of Cachiche', tag: 'Ica · Mysticism', description: 'Land of legends, the enigmatic 7-Headed Palm, and countryside traditions.' },
    pt: { name: 'Bruxas de Cachiche', tag: 'Ica · Misticismo', description: 'Terra de lendas, a enigmática Palmeira de 7 Cabeças e tradições do vale.' },
    fr: { name: 'Sorcières de Cachiche', tag: 'Ica · Mysticisme', description: 'Terre de légendes, du palmier à 7 têtes et des traditions rurales d’Ica.' },
    de: { name: 'Hexendorf Cachiche', tag: 'Ica · Mystik', description: 'Ort voller Legenden, mit der geheimnisvollen 7-köpfigen Palme und alten Traditionen.' }
  },
  nasca: {
    en: { name: 'Nazca Lines', tag: 'Nazca · Archaeology', description: 'Cessna scenic flights to admire the Hummingbird, Monkey, and Spider from above.' },
    pt: { name: 'Linhas de Nasca', tag: 'Nasca · Arqueologia', description: 'Sobrevoos em aviões Cessna para admirar o Beija-flor, o Macaco e a Aranha do alto.' },
    fr: { name: 'Lignes de Nasca', tag: 'Nasca · Archéologie', description: 'Survols en Cessna pour admirer le Colibri, le Singe et l’Araignée depuis le ciel.' },
    de: { name: 'Nazca-Linien', tag: 'Nazca · Archäologie', description: 'Cessna-Rundflüge über den Kolibri, den Affen und die Spinne aus der Vogelperspektive.' }
  },
  'playas-paracas': {
    en: { name: 'Red Beach & La Mina', tag: 'National Reserve', description: 'Turquoise waters and unique crimson sand contrasts where desert meets the Pacific.' },
    pt: { name: 'Praia Vermelha & La Mina', tag: 'Reserva Nacional', description: 'Águas turquesas e contrastes únicos de areia avermelhada onde o deserto encontra o mar.' },
    fr: { name: 'Plage Rouge & La Mina', tag: 'Réserve Nationale', description: 'Eaux turquoise et contrastes de sable rouge là où le désert rejoint le Pacifique.' },
    de: { name: 'Roter Strand & La Mina', tag: 'Nationalreservat', description: 'Türkisfarbenes Wasser und roter Sand, wo die Wüste auf den Pazifik trifft.' }
  },
  'canon-perdidos': {
    en: { name: 'Canyon of the Lost', tag: 'Ocucaje · Expedition', description: '4x4 off-road adventure into deep ancient paleontological desert gorges.' },
    pt: { name: 'Cânion dos Perdidos', tag: 'Ocucaje · Expedição', description: 'Aventura 4x4 até profundas fendas paleontológicas milenares em Ocucaje.' },
    fr: { name: 'Canyon des Perdus', tag: 'Ocucaje · Expédition', description: 'Aventure 4x4 vers de profondes gorges paléontologiques millénaires à Ocucaje.' },
    de: { name: 'Canyon der Verlorenen', tag: 'Ocucaje · Expedition', description: '4x4-Abenteuer zu tiefen prähistorischen Schluchten in der Wüste von Ocucaje.' }
  }
};

const QUOTES_I18N = {
  en: [
    {
      quote: 'Sunset over the dunes of <i>Huacachina</i> and the dune buggy ride were the most thrilling experience of our trip in Peru. Buganvilla Tours’ punctuality and warmth exceeded every expectation.',
      author: 'Valdivia Morales Family',
      tag: 'Travelers from Lima · Huacachina & Sandboard Tour'
    },
    {
      quote: 'Seeing sea lions and penguins at the <i>Ballestas Islands</i> on a spotless boat with certified gear gave us total peace of mind. Their 24 years of experience shine through in every detail.',
      author: 'Claire & Thomas Dubois',
      tag: 'Visitors from France · Paracas & Reserve Tour'
    },
    {
      quote: 'Flying over the <i>Nazca Lines</i> was simply unforgettable. Every airfield formality was handled smoothly, professionally, and transparently by Buganvilla.',
      author: 'Carlos E. Benavides',
      tag: 'Corporate Traveler · Nazca Flight & Pisco Route'
    }
  ],
  pt: [
    {
      quote: 'O pôr do sol nas dunas de <i>Huacachina</i> e o passeio de buggy foram a experiência mais emocionante da nossa viagem pelo Peru. A pontualidade da Buganvilla Tours superou tudo.',
      author: 'Família Valdivia Morales',
      tag: 'Viajantes de Lima · Tour Huacachina & Sandboard'
    },
    {
      quote: 'Ver leões-marinhos e pinguins nas <i>Ilhas Ballestas</i> com uma embarcação impecável deu total tranquilidade. Seus 24 anos de experiência aparecem em cada detalhe.',
      author: 'Claire & Thomas Dubois',
      tag: 'Turistas da França · Tour Paracas & Reserva'
    },
    {
      quote: 'O sobrevoo às <i>Linhas de Nasca</i> foi impressionante. Todo o processo no aeródromo foi coordenado pela Buganvilla com agilidade e transparência.',
      author: 'Carlos E. Benavides',
      tag: 'Viajante Corporativo · Sobrevoo Nasca & Rota do Pisco'
    }
  ],
  fr: [
    {
      quote: 'Le coucher de soleil sur les dunes de <i>Huacachina</i> en buggy fut l’expérience la plus forte de notre voyage au Pérou. La ponctualité de Buganvilla Tours a dépassé nos attentes.',
      author: 'Famille Valdivia Morales',
      tag: 'Voyageurs de Lima · Circuit Huacachina & Sandboard'
    },
    {
      quote: 'Observer les lions de mer et manchots aux <i>îles Ballestas</i> dans une embarcation impeccable nous a rassurés. Leurs 24 ans d’expérience se ressentent partout.',
      author: 'Claire & Thomas Dubois',
      tag: 'Visiteurs de France · Circuit Paracas'
    },
    {
      quote: 'Le survol des <i>lignes de Nasca</i> était grandiose. Chaque formalité à l’aérodrome a été gérée avec rigueur et transparence par Buganvilla.',
      author: 'Carlos E. Benavides',
      tag: 'Voyageur d’affaires · Survol Nasca & Route du Pisco'
    }
  ],
  de: [
    {
      quote: 'Der Sonnenuntergang über den Dünen von <i>Huacachina</i> und die Buggy-Fahrt waren der Höhepunkt unserer Peru-Reise. Pünktlichkeit und Herzlichkeit übertrafen alle Erwartungen.',
      author: 'Familie Valdivia Morales',
      tag: 'Reisende aus Lima · Tour Huacachina & Sandboard'
    },
    {
      quote: 'Seelöwen und Pinguine auf den <i>Ballestas-Inseln</i> von einem erstklassigen Boot aus zu sehen, gab uns volle Sicherheit. 24 Jahre Erfahrung spürt man in jedem Detail.',
      author: 'Claire & Thomas Dubois',
      tag: 'Gäste aus Frankreich · Paracas-Tour'
    },
    {
      quote: 'Der Rundflug über die <i>Nazca-Linien</i> war schlicht unvergesslich. Alle Abläufe am Flugplatz wurden professionell und reibungslos von Buganvilla organisiert.',
      author: 'Carlos E. Benavides',
      tag: 'Geschäftsreisender · Nazca-Rundflug & Pisco-Route'
    }
  ]
};

function t(esText) {
  if (!esText || currentLang === 'es') return esText;
  const entry = TEXT_LOOKUP[String(esText).trim()];
  if (entry && entry[currentLang]) return entry[currentLang];
  return esText;
}

function translatePackageData(pkg) {
  if (!pkg || currentLang === 'es') return pkg;
  const packMap = PACKAGES_I18N[Number(pkg.id)];
  if (!packMap || !packMap[currentLang]) return pkg;
  const tr = packMap[currentLang];
  return Object.assign({}, pkg, {
    name: tr.name || pkg.name,
    duration: tr.duration || pkg.duration,
    description: tr.description || pkg.description,
    highlights: tr.highlights || pkg.highlights
  });
}

function translateDestinationData(dest) {
  if (!dest || currentLang === 'es') return dest;
  const slugKey = String(dest.slug || dest.id || '').toLowerCase();
  const destMap = DESTINATIONS_I18N[slugKey];
  if (!destMap || !destMap[currentLang]) return dest;
  const tr = destMap[currentLang];
  return Object.assign({}, dest, {
    name: tr.name || dest.name,
    tag: tr.tag || dest.tag,
    description: tr.description || dest.description
  });
}

function translateQuoteList(esQuotes) {
  if (currentLang === 'es' || !QUOTES_I18N[currentLang]) return esQuotes;
  return QUOTES_I18N[currentLang];
}

function _translateTextNodes(root) {
  const skipTags = new Set(['SCRIPT', 'STYLE', 'CODE', 'PRE', 'NOSCRIPT']);
  const skipContainers = new Set([
    'homePackagesContainer',
    'homeDestinationsGrid',
    'clientBookingsTable',
    'clientFullBookingsTable',
    'adminBookingsTable',
    'adminPackagesTable',
    'adminDestinationsTable',
    'adminUsersTable',
    'adminMessagesList',
    'admRecentBookingsBody',
    'wSummaryBox',
    'planDrawerContent',
    'langDropdown',
    'currencyDropdown'
  ]);

  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
    acceptNode(node) {
      let el = node.parentElement;
      if (!el || skipTags.has(el.tagName)) return NodeFilter.FILTER_REJECT;
      // Do not overwrite rich HTML targets handled separately
      if (el.id === 'pubHeroTitle' || el.classList.contains('manifesto-title') || el.classList.contains('story-title')) {
        return NodeFilter.FILTER_REJECT;
      }
      while (el) {
        if (el.id && skipContainers.has(el.id)) return NodeFilter.FILTER_REJECT;
        el = el.parentElement;
      }
      return node.nodeValue && node.nodeValue.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
    }
  });

  const nodes = [];
  let n;
  while ((n = walker.nextNode())) nodes.push(n);

  nodes.forEach(node => {
    if (node._origText === undefined) {
      node._origText = node.nodeValue;
    }
    const raw = node._origText;
    const trimmed = raw.trim();
    const translated = t(trimmed);
    if (translated !== trimmed) {
      node.nodeValue = raw.replace(trimmed, translated);
    } else if (currentLang === 'es') {
      node.nodeValue = raw;
    }
  });
}

function applyPageTranslations(lang = currentLang) {
  currentLang = SUPPORTED_LANGUAGES[lang] ? lang : 'es';
  document.documentElement.lang = currentLang;

  // Update navbar & mobile switcher labels
  const meta = SUPPORTED_LANGUAGES[currentLang];
  const codeBadge = document.getElementById('langCodeBadge');
  const labelEl = document.getElementById('langLabel');
  if (codeBadge) codeBadge.textContent = meta.code;
  if (labelEl) labelEl.textContent = meta.name;

  document.querySelectorAll('#langDropdown .currency-dropdown-opt').forEach(btn => {
    btn.classList.toggle('active', btn.getAttribute('data-lang') === currentLang);
  });
  const mobSel = document.getElementById('mobileLangSelect');
  if (mobSel) mobSel.value = currentLang;

  // Rich HTML blocks (with <i> tags)
  Object.entries(HTML_TRANSLATIONS).forEach(([selector, langMap]) => {
    const el = document.querySelector(selector);
    if (!el) return;
    if (langMap[currentLang]) el.innerHTML = langMap[currentLang];
  });

  // Static text nodes across page
  _translateTextNodes(document.body);
}

function toggleLangDropdown(e) {
  if (e) e.stopPropagation();
  const curDrop = document.getElementById('currencyDropdown');
  if (curDrop) curDrop.classList.remove('show');
  const userDrop = document.getElementById('userDropdown');
  if (userDrop) userDrop.classList.remove('show');
  const dropdown = document.getElementById('langDropdown');
  if (dropdown) dropdown.classList.toggle('show');
}

function setLanguage(lang, e) {
  if (e) e.stopPropagation();
  if (!SUPPORTED_LANGUAGES[lang]) return;
  currentLang = lang;
  localStorage.setItem('buganvilla_lang', lang);

  const dropdown = document.getElementById('langDropdown');
  if (dropdown) dropdown.classList.remove('show');

  applyPageTranslations(lang);

  // Re-render dynamic JS sections in active language
  if (typeof renderHomePackages === 'function') renderHomePackages();
  if (typeof renderHomeDestinations === 'function') renderHomeDestinations();
  if (typeof renderPlanDrawer === 'function') renderPlanDrawer();
  if (typeof renderQuote === 'function' && typeof activeQuoteIndex !== 'undefined') renderQuote(activeQuoteIndex);
  if (typeof renderSummaryStep === 'function' && document.getElementById('step-3')?.style.display !== 'none') {
    renderSummaryStep();
  }
  if (document.getElementById('view-client-dashboard')?.classList.contains('active') && typeof initClientDashboard === 'function') {
    initClientDashboard();
  }
}

window.SUPPORTED_LANGUAGES = SUPPORTED_LANGUAGES;
window.t = t;
window.translatePackageData = translatePackageData;
window.translateDestinationData = translateDestinationData;
window.translateQuoteList = translateQuoteList;
window.applyPageTranslations = applyPageTranslations;
window.toggleLangDropdown = toggleLangDropdown;
window.setLanguage = setLanguage;
