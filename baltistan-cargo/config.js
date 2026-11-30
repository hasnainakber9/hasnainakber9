// Public settings. Customers can read this file, so keep trucker costs out of it
// (those live in the operator board's Settings tab).
window.BC_CONFIG = {
  brand: "Baltistan Cargo",
  // Your business WhatsApp number in international format, digits only, e.g. "923001234567".
  // While empty, the booking button opens WhatsApp and lets the customer pick the contact.
  whatsappNumber: "923484546990",
  // Street address of the Rawalpindi hub where suppliers drop parcels for Skardu shops.
  // While empty, shop address labels say the address is shared on WhatsApp.
  hubAddress: "",
  rates: {
    // Customer price per kg by direction. Placeholder values: replace after real trucker quotes.
    perKg: { up: 45, down: 23 },
    minCharge: 500, // smallest freight charge per booking
    doorPickup: 200, // flat fee
    doorDelivery: 200, // flat fee
    codPct: 0.03, // fee on cash collected for the sender
    codMin: 100,
  },
};
