import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

function formatShortDate(value) {
  return new Date(value).toLocaleDateString('en', { month: 'short', day: 'numeric' });
}

export function RetentionDecay({ data }) {
  return (
    <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
      <CardHeader>
        <CardTitle>Retention Decay</CardTitle>
        <CardDescription>Projected retention strength over the next week</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="h-64">
          {data?.length ? (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data}>
                <CartesianGrid strokeDasharray="4 4" stroke="rgba(0,0,0,0.2)" />
                <XAxis dataKey="date" tickFormatter={formatShortDate} />
                <YAxis domain={[0, 100]} />
                <Tooltip
                  labelFormatter={formatShortDate}
                  contentStyle={{ borderRadius: '0px', border: '2px solid black', boxShadow: '4px 4px 0px 0px #000' }}
                />
                <Area
                  type="monotone"
                  dataKey="retention_strength"
                  stroke="black"
                  fill="rgba(0,0,0,0.18)"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
              Retention forecasting will appear after your first scored concept.
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
