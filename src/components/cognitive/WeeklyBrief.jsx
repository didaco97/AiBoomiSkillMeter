import { Loader2 } from 'lucide-react';

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export function WeeklyBrief({ brief, loading, profile, summary }) {
  const fallbackLines = [
    profile?.best_focus_window
      ? `Your best focus window currently trends around ${profile.best_focus_window}.`
      : 'Your best focus window will appear once more study-room sessions are linked to concepts.',
    summary?.laggedConcepts
      ? `${summary.laggedConcepts} concept${summary.laggedConcepts === 1 ? '' : 's'} currently show an active lag zone.`
      : 'No active lag zones are standing out right now.',
    summary?.pendingRecallCount
      ? `${summary.pendingRecallCount} recall session${summary.pendingRecallCount === 1 ? '' : 's'} are waiting in your queue.`
      : 'Your recall queue is clear at the moment.',
  ];

  return (
    <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
      <CardHeader>
        <CardTitle>Weekly Brief</CardTitle>
        <CardDescription>A short read on your current learning profile</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm text-muted-foreground">
        {loading ? (
          <div className="flex items-center gap-2">
            <Loader2 className="h-4 w-4 animate-spin" />
            Building your weekly brief...
          </div>
        ) : brief ? (
          <>
            <div>
              <p className="text-base font-semibold text-foreground">{brief.headline}</p>
              <p className="mt-2">{brief.summary}</p>
            </div>

            {brief.focusAreas?.length ? (
              <div>
                <p className="font-medium text-foreground">Focus Areas</p>
                <ul className="mt-2 list-disc space-y-2 pl-5">
                  {brief.focusAreas.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            ) : null}

            {brief.recommendedActions?.length ? (
              <div>
                <p className="font-medium text-foreground">Recommended Actions</p>
                <ul className="mt-2 list-disc space-y-2 pl-5">
                  {brief.recommendedActions.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </>
        ) : (
          fallbackLines.map((line) => (
            <p key={line}>{line}</p>
          ))
        )}
      </CardContent>
    </Card>
  );
}
