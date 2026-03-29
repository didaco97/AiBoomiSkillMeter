import React, { useEffect, useMemo, useState } from 'react';
import { Dialog, DialogContent, DialogFooter, DialogTitle } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Calendar } from '@/components/ui/calendar';
import { toast } from 'sonner';
import { CreditCard, CheckCircle2, Clock, Loader2 } from 'lucide-react';
import { format } from 'date-fns';
import api from '../../api/api';

const FALLBACK_TIME_SLOTS = ['10:00', '11:00', '14:00', '16:00', '18:00'];
const TOPIC_LABELS = {
    'mock-interview': 'Mock Interview',
    'resume-review': 'Resume Review',
    'career-guidance': 'Career Guidance',
};

function normalizeAvailability(availability) {
    if (!availability || typeof availability !== 'object' || Array.isArray(availability)) {
        return null;
    }

    return Object.fromEntries(
        Object.entries(availability).map(([day, times]) => [
            day,
            Array.isArray(times)
                ? times.map((time) => String(time).slice(0, 5))
                : [],
        ])
    );
}

function buildScheduledStart(selectedDate, slotValue) {
    const [hours, minutes] = slotValue.split(':').map(Number);
    const scheduledDate = new Date(selectedDate);
    scheduledDate.setHours(hours, minutes, 0, 0);
    return scheduledDate;
}

function formatSlotLabel(slotValue) {
    return format(buildScheduledStart(new Date(), slotValue), 'hh:mm a');
}

function getBookingErrorMessage(error) {
    const data = error?.response?.data;
    if (!data) {
        return 'Booking failed. Please try again.';
    }

    if (typeof data.detail === 'string') {
        return data.detail;
    }

    for (const key of ['requestedStartTime', 'slot', 'durationMinutes', 'mentor', 'topic']) {
        const value = data[key];
        if (Array.isArray(value) && value.length > 0) {
            return value[0];
        }
        if (typeof value === 'string') {
            return value;
        }
    }

    return 'Booking failed. Please try again.';
}

export default function BookingModal({ isOpen, onClose, mentor, onBookingComplete }) {
    const [step, setStep] = useState(1);
    const [date, setDate] = useState(new Date());
    const [timeSlot, setTimeSlot] = useState('');
    const [duration, setDuration] = useState(30);
    const [topic, setTopic] = useState('mock-interview');
    const [isProcessing, setIsProcessing] = useState(false);

    const durations = [15, 30, 45, 60];
    const availability = normalizeAvailability(mentor?.availability);
    const selectedDayKey = format(date, 'EEE');
    const hasConfiguredAvailability = availability
        ? Object.values(availability).some((times) => Array.isArray(times) && times.length > 0)
        : false;
    const timeSlots = useMemo(() => {
        if (!mentor) return [];
        const availableSlots = hasConfiguredAvailability
            ? (availability?.[selectedDayKey] || [])
            : FALLBACK_TIME_SLOTS;

        return availableSlots.filter((slotValue) => buildScheduledStart(date, slotValue) > new Date());
    }, [mentor, availability, date, hasConfiguredAvailability, selectedDayKey]);

    const ratePerMin = parseFloat(String(mentor?.price || '').match(/[\d.]+/)?.[0] || '10');
    const sessionCost = Math.round(ratePerMin * duration);
    const platformFee = 50;
    const totalCost = sessionCost + platformFee;
    const selectedTopicLabel = TOPIC_LABELS[topic] || topic;

    useEffect(() => {
        if (timeSlot && !timeSlots.includes(timeSlot)) {
            setTimeSlot('');
        }
    }, [timeSlot, timeSlots]);

    if (!mentor) return null;

    const reset = () => {
        setStep(1);
        setDate(new Date());
        setTimeSlot('');
        setDuration(30);
        setTopic('mock-interview');
        setIsProcessing(false);
        onClose();
    };

    const handlePayment = async () => {
        if (!timeSlot) {
            toast.error('Please select a time slot');
            return;
        }

        setIsProcessing(true);
        try {
            const scheduledStart = buildScheduledStart(date, timeSlot);
            const bookingData = {
                mentor: mentor.id,
                topic: selectedTopicLabel,
                amountPaid: totalCost,
                requestedStartTime: scheduledStart.toISOString(),
                durationMinutes: duration,
            };

            await api.post('/bookings/request/', bookingData);
            setStep(3);
            toast.success(`Booking request sent to ${mentor.name}!`);
        } catch (error) {
            console.error(error);
            toast.error(getBookingErrorMessage(error));
        } finally {
            setIsProcessing(false);
        }
    };

    return (
        <Dialog
            open={isOpen}
            onOpenChange={(open) => {
                if (!open) {
                    reset();
                }
            }}
        >
            <DialogContent className="sm:max-w-[800px] border-4 border-black p-0 overflow-hidden font-sans rounded-none shadow-[8px_8px_0px_0px_#000]">
                <div className="bg-yellow-300 p-6 border-b-4 border-black">
                    <DialogTitle className="text-2xl font-black uppercase tracking-tighter flex items-center gap-3">
                        {step === 3 ? <CheckCircle2 className="h-8 w-8" /> : <Clock className="h-8 w-8" />}
                        {step === 1 && 'Start Booking'}
                        {step === 2 && 'Confirm & Pay'}
                        {step === 3 && 'Booking Success!'}
                    </DialogTitle>
                </div>

                <div className="p-6 bg-white min-h-[300px]">
                    {step === 1 && (
                        <div className="space-y-8">
                            <div className="flex items-center gap-6 bg-gray-50 p-6 border-2 border-black">
                                <img src={mentor.image} alt={mentor.name} className="w-20 h-20 rounded-full border-2 border-black bg-white" />
                                <div>
                                    <h3 className="font-black text-xl">{mentor.name}</h3>
                                    <p className="font-bold text-gray-500 text-base">{mentor.role}</p>
                                    <p className="text-sm font-bold mt-2 bg-green-200 inline-block px-3 py-1 border border-black">{mentor.price}</p>
                                </div>
                            </div>

                            <div className="space-y-6">
                                <div>
                                    <Label className="font-black uppercase mb-3 block text-base">Select Topic</Label>
                                    <RadioGroup value={topic} onValueChange={setTopic} className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                        {Object.entries(TOPIC_LABELS).map(([value, label], index) => (
                                            <div
                                                key={value}
                                                className={`border-2 border-black p-4 cursor-pointer hover:bg-gray-100 flex items-center space-x-3 ${topic === value ? 'bg-black text-white' : ''} transition-colors`}
                                            >
                                                <RadioGroupItem value={value} id={`booking-topic-${index}`} className="border-2 border-current h-5 w-5" />
                                                <Label htmlFor={`booking-topic-${index}`} className="font-bold cursor-pointer uppercase text-sm">
                                                    {label}
                                                </Label>
                                            </div>
                                        ))}
                                    </RadioGroup>
                                </div>

                                <div className="grid grid-cols-1 md:grid-cols-5 gap-8">
                                    <div className="md:col-span-3 space-y-3">
                                        <Label className="font-black uppercase text-base">Select Date</Label>
                                        <div className="border-2 border-black p-4 flex justify-center bg-white">
                                            <Calendar
                                                mode="single"
                                                selected={date}
                                                onSelect={(selectedDate) => selectedDate && setDate(selectedDate)}
                                                disabled={(calendarDate) => calendarDate < new Date(new Date().setHours(0, 0, 0, 0))}
                                                className="rounded-md border shadow p-3 pointer-events-auto"
                                            />
                                        </div>
                                    </div>

                                    <div className="md:col-span-2 space-y-6">
                                        <div className="space-y-3">
                                            <Label className="font-black uppercase text-base">Available Slots</Label>
                                            <div className="grid grid-cols-1 gap-3 max-h-[220px] overflow-y-auto pr-2 custom-scrollbar">
                                                {timeSlots.length > 0 ? (
                                                    timeSlots.map((time) => (
                                                        <Button
                                                            key={time}
                                                            variant="outline"
                                                            onClick={() => setTimeSlot(time)}
                                                            className={`w-full justify-start font-bold border-2 border-black rounded-none h-12 text-base ${timeSlot === time ? 'bg-[#ff00ff] text-white hover:bg-[#d900d9]' : 'hover:bg-gray-100'}`}
                                                        >
                                                            <Clock className="mr-3 h-5 w-5" /> {formatSlotLabel(time)}
                                                        </Button>
                                                    ))
                                                ) : (
                                                    <div className="border-2 border-dashed border-gray-300 p-4 text-center text-sm font-bold text-gray-500">
                                                        No slots available on {format(date, 'EEE')}. Pick another day.
                                                    </div>
                                                )}
                                            </div>
                                        </div>

                                        <div className="space-y-3">
                                            <Label className="font-black uppercase text-base">Duration</Label>
                                            <div className="grid grid-cols-4 gap-2">
                                                {durations.map((minutes) => (
                                                    <div
                                                        key={minutes}
                                                        onClick={() => setDuration(minutes)}
                                                        className={`cursor-pointer border-2 border-black p-2 text-center font-bold text-sm hover:bg-gray-100 ${duration === minutes ? 'bg-black text-white' : 'bg-white'}`}
                                                    >
                                                        {minutes}
                                                    </div>
                                                ))}
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}

                    {step === 2 && (
                        <div className="space-y-6">
                            <div className="border-2 border-black p-6 bg-gray-50 text-center space-y-4">
                                <div className="text-4xl font-black mb-2">Rs. {totalCost}</div>
                                <div className="space-y-1 text-sm font-bold text-gray-600 border-t-2 border-black pt-4">
                                    <div className="flex justify-between">
                                        <span>Session ({duration} mins @ Rs. {ratePerMin}/min)</span>
                                        <span>Rs. {sessionCost}</span>
                                    </div>
                                    <div className="flex justify-between">
                                        <span>Platform Fee</span>
                                        <span>Rs. {platformFee}</span>
                                    </div>
                                    <div className="flex justify-between text-black text-lg pt-2 border-t-2 border-dashed border-gray-400">
                                        <span>Total</span>
                                        <span>Rs. {totalCost}</span>
                                    </div>
                                </div>
                            </div>

                            <div className="bg-blue-50 p-4 border-l-4 border-blue-500 font-bold text-sm">
                                <p>Date: {format(date, 'PPP')} at {timeSlot ? formatSlotLabel(timeSlot) : 'Select a slot'}</p>
                                <p>Topic: {selectedTopicLabel.toUpperCase()}</p>
                            </div>

                            <div className="space-y-3">
                                <Label className="font-black uppercase">Payment Method</Label>
                                <div className="border-2 border-black p-4 flex items-center justify-between bg-white cursor-pointer hover:bg-gray-50">
                                    <div className="flex items-center gap-3">
                                        <div className="bg-[#4ecdc4] p-2 border border-black"><CreditCard className="h-5 w-5" /></div>
                                        <div>
                                            <p className="font-bold">razorpay</p>
                                            <p className="text-xs text-gray-500 font-bold">UPI, Cards, Netbanking</p>
                                        </div>
                                    </div>
                                    <div className="h-4 w-4 rounded-full border-2 border-black bg-black" />
                                </div>
                            </div>
                        </div>
                    )}

                    {step === 3 && (
                        <div className="flex flex-col items-center justify-center text-center space-y-6 py-6">
                            <div className="bg-yellow-300 p-6 rounded-full border-4 border-black shadow-[4px_4px_0px_0px_#000] animate-bounce">
                                <Clock className="h-16 w-16 text-black" />
                            </div>
                            <div>
                                <h3 className="text-2xl font-black uppercase mb-2">Request Sent!</h3>
                                <p className="font-bold text-gray-600 max-w-xs mx-auto">
                                    Your request has been sent to {mentor.name}. You'll be notified once they accept.
                                </p>
                            </div>
                            <div className="bg-gray-100 p-4 border-2 border-black w-full font-mono text-sm">
                                Request ID: REQ-{Math.floor(Math.random() * 100000)}
                            </div>
                        </div>
                    )}
                </div>

                <DialogFooter className="border-t-4 border-black p-4 bg-gray-100 sm:justify-between">
                    {step < 3 && (
                        <Button
                            variant="outline"
                            onClick={step === 1 ? reset : () => setStep(1)}
                            className="font-bold border-2 border-black rounded-none hover:bg-white"
                        >
                            Cancel
                        </Button>
                    )}

                    {step === 1 && (
                        <Button
                            onClick={() => {
                                if (timeSlots.length === 0) {
                                    toast.error('No slots available for the selected day');
                                    return;
                                }
                                if (!timeSlot) {
                                    toast.error('Please select a time slot');
                                    return;
                                }
                                setStep(2);
                            }}
                            className="font-black uppercase tracking-wider bg-black text-white hover:bg-[#4ecdc4] hover:text-black border-2 border-black rounded-none shadow-[4px_4px_0px_0px_#000] ml-auto"
                        >
                            Continue to Pay
                        </Button>
                    )}

                    {step === 2 && (
                        <Button
                            onClick={handlePayment}
                            disabled={isProcessing}
                            className="font-black uppercase tracking-wider bg-black text-white hover:bg-[#4ecdc4] hover:text-black border-2 border-black rounded-none shadow-[4px_4px_0px_0px_#000] w-full sm:w-auto ml-auto"
                        >
                            {isProcessing ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" /> Processing...</> : 'Pay Securely'}
                        </Button>
                    )}

                    {step === 3 && (
                        <Button
                            onClick={() => {
                                reset();
                                onBookingComplete?.();
                            }}
                            className="w-full font-black uppercase tracking-wider bg-black text-white hover:bg-[#4ecdc4] hover:text-black border-2 border-black rounded-none shadow-[4px_4px_0px_0px_#000]"
                        >
                            Go to My Sessions
                        </Button>
                    )}
                </DialogFooter>
            </DialogContent>
        </Dialog>
    );
}
