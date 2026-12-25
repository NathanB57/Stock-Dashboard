from datetime import date
from unittest import TestCase
from unittest.mock import patch
from overview import performance, yields

class OverviewTests(TestCase):
    def test_month_end_and_weekend(self):
        end=date(2024,3,31)
        values={date(2024,2,29):100,date(2024,3,22):125,end:110}
        self.assertEqual(performance(values,end),dict(close=110,week=-12,month=10))

    @patch('overview.read',side_effect=[b'Date,10 Yr,2 Yr,5 Yr\n01/02/2026,4.1,3,4',b'Date,10 Yr,2 Yr,5 Yr\n12/31/2025,4,3.1,4'])
    def test_year_boundary(self,read):
        rates=yields(date(2026,1,2))
        self.assertEqual(rates['rows'],{'10 Yr':[4.1,10],'2 Yr':[3,-10],'5 Yr':[4,0]})
