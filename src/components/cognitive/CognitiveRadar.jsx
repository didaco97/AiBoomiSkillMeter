import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer, Tooltip } from 'recharts';

export function CognitiveRadar({ data }) {
  return (
    <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
      <CardHeader>
        <CardTitle>Learning Profile</CardTitle>
        <CardDescription>Core cognitive dimensions across your scored concepts</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="h-72">
          {data?.length ? (
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={data}>
                <PolarGrid stroke="black" />
                <PolarAngleAxis dataKey="metric" tick={{ fill: 'black', fontSize: 12 }} />
                <Tooltip
                  contentStyle={{ borderRadius: '0px', border: '2px solid black', boxShadow: '4px 4px 0px 0px #000' }}
                />
                <Radar
                  dataKey="value"
                  stroke="black"
                  fill="black"
                  fillOpacity={0.18}
                  strokeWidth={2}
                />
              </RadarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
              Complete a few concepts to unlock this view.
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
