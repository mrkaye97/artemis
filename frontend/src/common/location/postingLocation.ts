import { components } from "types/schema";

type Posting = components["schemas"]["PostingWithCompany"];

const unitedStates = "United States";

export default function createLocationText(posting: Posting) {
  if (
    posting.is_remote &&
    posting.geo_subdivision &&
    posting.country &&
    posting.country === unitedStates
  ) {
    return `Remote, ${posting.geo_subdivision}`;
  } else if (
    posting.is_remote &&
    posting.geo_subdivision &&
    posting.country &&
    posting.country !== unitedStates
  ) {
    return `Remote, ${posting.geo_subdivision}, ${posting.country}`;
  } else if (posting.is_remote && posting.country) {
    return `Remote, ${posting.country}`;
  } else if (posting.is_remote) {
    return "Remote";
  } else if (
    posting.country === unitedStates &&
    posting.city &&
    posting.geo_subdivision
  ) {
    return `${posting.city}, ${posting.geo_subdivision}`;
  } else if (
    posting.country !== unitedStates &&
    posting.city &&
    posting.geo_subdivision
  ) {
    return `${posting.city}, ${posting.country}`;
  } else if (posting.country === unitedStates && posting.geo_subdivision) {
    return `${posting.geo_subdivision}, United States`;
  } else if (posting.country === unitedStates && posting.city) {
    return `${posting.city}, ${posting.country}`;
  } else if (posting.country !== unitedStates && posting.geo_subdivision) {
    return `${posting.geo_subdivision}, United States`;
  } else if (
    posting.country !== unitedStates &&
    posting.city &&
    posting.country
  ) {
    return `${posting.city}, ${posting.country}`;
  } else if (
    posting.country !== unitedStates &&
    posting.city &&
    !posting.country
  ) {
    return `${posting.city}`;
  } else if (posting.country && !posting.city && !posting.geo_subdivision) {
    return posting.country;
  } else if (posting.city && !posting.country && !posting.geo_subdivision) {
    return posting.city;
  } else {
    return "";
  }
}
