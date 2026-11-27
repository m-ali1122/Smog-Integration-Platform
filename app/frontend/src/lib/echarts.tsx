import ReactEChartsCore from 'echarts-for-react/lib/core'
import * as echarts from 'echarts/core'
import { LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent, DataZoomComponent, MarkLineComponent, MarkAreaComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { CSSProperties } from 'react'

echarts.use([LineChart, BarChart, GridComponent, TooltipComponent, LegendComponent, DataZoomComponent, MarkLineComponent, MarkAreaComponent, CanvasRenderer])

export const baseText = { fontFamily: 'Inter, system-ui, sans-serif', color: '#3d4a5e' }
export function Chart({ option, style, dark }: { option: any; style?: CSSProperties; dark?: boolean }) {
  return (
    <ReactEChartsCore echarts={echarts} option={{ textStyle: baseText, animation: false, backgroundColor: 'transparent', ...option }} style={{ height: 320, width: '100%', ...style }} notMerge lazyUpdate theme={dark ? 'dark' : undefined} />
  )
}
