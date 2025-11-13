function isValidDate(d: Date): boolean {
  return d instanceof Date && !isNaN(d.getTime());
}

export function reformatDate(inputDate: string) {
  // Adding "Z" here is a hack to trick the Date object into thinking the date is in UTC
  const proposedDate = new Date(inputDate + "Z");

  const dateObject = isValidDate(proposedDate)
    ? proposedDate
    : new Date(inputDate);

  return dateObject.toLocaleString(undefined, {
    month: "numeric",
    day: "numeric",
    year: "2-digit",
  });
}

export function isDateWithinThreeDays(dateString: string): boolean {
  const updatedAtDate: Date = new Date(dateString);
  const currentDate: Date = new Date();

  const timeDifference: number =
    currentDate.getTime() - updatedAtDate.getTime();

  const daysDifference: number = timeDifference / (1000 * 60 * 60 * 24);

  return daysDifference <= 3;
}

export function areDatesMoreThanTwoWeeksApart(
  date1: Date | string,
  date2: Date | string,
): boolean {
  const d1 = new Date(date1);
  const d2 = new Date(date2);

  const time1 = d1.getTime();
  const time2 = d2.getTime();

  const differenceInMillis = Math.abs(time1 - time2);

  const twoWeeksInMillis = 14 * 24 * 60 * 60 * 1000;

  return differenceInMillis > twoWeeksInMillis;
}
