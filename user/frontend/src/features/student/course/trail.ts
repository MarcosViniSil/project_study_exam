import type { CourseTrail, TrailLesson, Week } from "../../../shared/api/types";

export interface TrailWeekGroup {
  week: Week;
  items: TrailLesson[];
  isDone: boolean;
}

export interface ComputedTrail {
  completedIds: Set<string>;
  completedCount: number;
  totalCount: number;
  progressPct: number;
  allDone: boolean;
  hiddenCount: number;
  nextItem: TrailLesson | null;
  selected: TrailLesson | null;
  visibleGroups: TrailWeekGroup[];
}

/** Compute unlocked weeks, progress stats and active lesson from a CourseTrail. */
export function computeTrail(
  trail: CourseTrail,
  requestedContentId?: string,
): ComputedTrail {
  const { items } = trail;
  const completedIds = new Set(trail.completed_content_ids);

  const orderedWeeks: Week[] = [];
  for (const item of items) {
    if (!orderedWeeks.some((week) => week.id === item.week.id)) {
      orderedWeeks.push(item.week);
    }
  }

  const weekIsDone = (weekId: string) => {
    const weekItems = items.filter((item) => item.week.id === weekId);
    return (
      weekItems.length > 0 &&
      weekItems.every((item) => completedIds.has(item.content.id))
    );
  };

  // Reveal all completed weeks plus the first incomplete week.
  const firstOpenWeek = orderedWeeks.findIndex((week) => !weekIsDone(week.id));
  const currentWeekIndex =
    firstOpenWeek === -1 ? orderedWeeks.length - 1 : firstOpenWeek;
  const visibleWeekIds = new Set(
    orderedWeeks.slice(0, currentWeekIndex + 1).map((week) => week.id),
  );

  const visibleItems = items.filter((item) => visibleWeekIds.has(item.week.id));
  const completedItems = items.filter((item) => completedIds.has(item.content.id));
  const nextItem =
    items.find((item) => !completedIds.has(item.content.id)) ?? null;

  const requested = requestedContentId
    ? items.find(
        (item) =>
          item.content.id === requestedContentId &&
          visibleWeekIds.has(item.week.id),
      ) ?? null
    : null;
  const fallback =
    nextItem ?? completedItems[completedItems.length - 1] ?? items[0] ?? null;

  const visibleGroups: TrailWeekGroup[] = orderedWeeks
    .filter((week) => visibleWeekIds.has(week.id))
    .map((week) => ({
      week,
      items: visibleItems.filter((item) => item.week.id === week.id),
      isDone: weekIsDone(week.id),
    }));

  return {
    completedIds,
    completedCount: completedItems.length,
    totalCount: items.length,
    progressPct: items.length
      ? Math.round((completedItems.length / items.length) * 100)
      : 0,
    allDone: items.length > 0 && nextItem === null,
    hiddenCount: items.length - visibleItems.length,
    nextItem,
    selected: requested ?? fallback,
    visibleGroups,
  };
}
