export function addItemToList<T>(list: T[], item: T) {
  return [...list, item];
}

export function removeItemFromList<T>(list: T[], item: T) {
  return list.filter((i) => i !== item);
}
