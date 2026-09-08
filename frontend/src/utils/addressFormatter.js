/**
 * Formats a complaint object or address string into a single continuous address line separated by commas.
 * Format: Door No,Street Address,Area,District,State,Country,Pincode
 * Examples:
 * 10/237,dharapuram,Erode,Tamil Nadu,India,638703
 * 85,Villiyanallur,Kuttalam,Nagapattinam,Tamil Nadu,609801
 */
export const formatAddress = (input) => {
  if (!input) return 'Tamil Nadu, India';

  // If input is an object containing structured address fields
  if (typeof input === 'object') {
    const door = input.door_no || input.door;
    const street = input.street || input.street_address;
    const area = input.area;
    const dist = input.district || input.city || input.machine?.customer?.city;
    const state = input.state || input.machine?.customer?.state;
    const country = input.country;
    const pin = input.pincode || input.pin || input.machine?.customer?.pincode;

    if (door || street || area || dist) {
      const parts = [
        door,
        street,
        area,
        dist,
        state,
        pin ? `PIN: ${pin}` : null,
        country
      ]
        .filter(Boolean)
        .map(s => String(s).trim())
        .filter(s => s.length > 0);

      if (parts.length > 0) {
        return parts.join(', ');
      }
    }

    // Check machine customer address if available
    if (input.machine?.customer?.address) {
      return input.machine.customer.address;
    }
    if (input.machine?.customer?.city) {
      return `${input.machine.customer.city}, ${input.machine.customer.state || 'Tamil Nadu'}`;
    }

    // Fallback to full_address or location property if structured fields are absent
    input = input.full_address || input.location || '';
  }

  if (typeof input !== 'string') return 'Tamil Nadu, India';

  const str = input.trim();
  if (!str || str.toLowerCase() === 'india') {
    return 'No. 14, SIDCO Industrial Estate, Guindy, Chennai, Tamil Nadu - 600032, India';
  }

  // Clean string by splitting on newlines or commas and removing any field labels
  const rawParts = str.split(/[\n,]+/);
  const cleanedParts = rawParts
    .map(part => part.replace(/^(Door No\.|Door No|Door|Street Address|Street|Area|District|City|State|Country|Pincode|PIN Code|PIN|Location)\s*:\s*/i, '').trim())
    .filter(part => part.length > 0);

  if (cleanedParts.length > 0) {
    const cleanedStr = cleanedParts.join(', ');
    if (cleanedStr.toLowerCase() === 'india') {
      return 'No. 14, SIDCO Industrial Estate, Guindy, Chennai, Tamil Nadu - 600032, India';
    }
    return cleanedStr;
  }

  return str;
};
