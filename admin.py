import typing as t

import dao
from flask import abort, redirect, request,Response,session
from flask.typing import ResponseReturnValue
from flask_admin import Admin, AdminIndexView, BaseView, expose
from flask_admin.contrib.sqla import ModelView
from flask_login import current_user, logout_user
from db import app, db
from model import DichVu, HoaDon, UserRoles
import csv
import io

class MyAdminIndexView(AdminIndexView):

    @expose("/")
    def index(self):
        return self.render("admin/index.html")
   


'''class DichVuView(ModelView):
    column_list = ["MADV", "TENDV", "LOAIDV", "GIA", "TONKHO"]
    column_searchable_list = ["TENDV", "LOAIDV"]
    column_filters = ["LOAIDV", "GIA"]
    def is_accessible(self)->bool:
        return current_user.is_authenticated and current_user.role in [UserRoles.STAFF, UserRoles.OWNER]
    def inaccessible_callback(self,name,**kwargs):
        return redirect("/admin")'''

class DichVuView(ModelView):
    column_list = ["MADV", "TENDV", "LOAIDV", "GIA","TONKHO"]
    column_searchable_list = ["TENDV", "LOAIDV"]
    column_filters = ["LOAIDV", "GIA"]
    def is_accessible(self)->bool:
        return (
            current_user.is_authenticated
            and session.get('admin_verified') is True
            and current_user.role in [UserRoles.STAFF, UserRoles.OWNER]
        )
    def inaccessible_callback(self,name,**kwargs):
        return redirect("/admin")

'''class MyStatView(BaseView):

    @expose("/")
    def index(self):
        return self.render("admin/stats.html")
    def is_accessible(self)->bool:
        return current_user.is_authenticated and current_user.role == 'OWNER'
        '''

class MyStatView(BaseView):
    @expose('/')
    def index(self,**kwargs):
        if not (current_user.is_authenticated and session.get ('admin_verified') and current_user.role == UserRoles.OWNER):
            return redirect('/admin')

        mode = request.args.get('mode', 'day')
        room_id=request.args.get('room_id','')

        rooms=dao.get_all_rooms_simple()
        stats_data = dao.stats_revenue_by_week(maphong=room_id) if mode == 'week' else dao.stats_revenue_by_day(maphong=room_id)
        hourly_trend = dao.stats_usage_trend_by_hour(maphong=room_id)
        room_stats=dao.stats_revenue_by_room(maphong=room_id,mode=mode)

        return self.render(
            'admin/stats.html',
            mode=mode,
            room_id=room_id,
            rooms=rooms,
            stats_data=stats_data,
            hourly_trend=hourly_trend,
            room_stats=room_stats
        )

    @expose('/export')
    def export(self,**kwargs):
        if not (current_user.is_authenticated and session.get('admin_verified') and current_user.role == UserRoles.OWNER):
            return redirect('/admin')

        mode = request.args.get('mode', 'day')
        room_id=request.args.get('room_id','')
        rows=dao.stats_revenue_by_room(maphong=room_id,mode=mode)

        if not rows:
            return "<script>alert('Không có dữ liệu báo cáo trong khoảng thời gian này'); history.back();</script>"

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            ['Period', 'Room Name', 'Bookings', 'Room Fee (VND)', 'Service Fee (VND)', 'Total Revenue (VND)'])
        period_label = 'Last 8 Weeks' if mode == 'week' else 'Last 14 Days'
        for r in rows:
            writer.writerow([
                period_label,
                r.tenphong,
                r.so_luot,
                r.tien_gio or 0,
                r.tien_dv or 0,
                r.tong_doanh_thu or 0
            ])

        filename = f"room_revenue_{mode}.csv"
        return Response(
            output.getvalue().encode('utf-8-sig'),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename={filename}'}
        )
    def is_accessible(self)->bool:
        return (current_user.is_authenticated
        and session.get('admin_verified') is True
        and current_user.role == UserRoles.OWNER
        )
    def inaccessible_callback(self, name, **kwargs):
        return redirect("/admin")




'''class MyLogoutView(BaseView):
    @expose("/")
    def index(self):
        logout_user()
        return redirect("/admin")
    def is_accessible(self) -> bool:
        return current_user.is_authenticated'''

class MyLogoutView(BaseView):
    @expose("/")
    def index(self):
        session.pop('admin_verified', None)
        return redirect("/")

    def is_accessible(self) -> bool:
        return current_user.is_authenticated

    def inaccessible_callback(self, name, **kwargs):
        return redirect("/")

# Khởi tạo Admin
admin = Admin(
    app=app,
    name="Karaoke Room Booking",
    url="/admin",  # Đường dẫn admin
    index_view=MyAdminIndexView(),
    
)

admin.add_view(DichVuView(DichVu, db.session, name="Food and drink"))
admin.add_view(MyStatView(name="Analystic"))
admin.add_view(MyLogoutView(name="Logout"))